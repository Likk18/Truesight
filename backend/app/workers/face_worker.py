from __future__ import annotations

import json
import logging
import os
import re
import sys
import threading
import time
from pathlib import Path
from typing import Any, Optional

from app.config import settings
from app.db.engine import SessionLocal
from app.db.repositories import Repository
from app.inference.fusion_adapter import FusionAdapter
from app.workers.events import event_bus, EventEnvelope
from app.workers.protocol import WorkerContext, WorkerStartResult, WorkerHealth

logger = logging.getLogger(__name__)

LEGACY_FACE_ROOT = Path(__file__).resolve().parents[1] / "legacy" / "face"
MODELS_DIR = LEGACY_FACE_ROOT / "models"
_LINE_RE = re.compile(r"^([A-Za-z]+)\s*(?:\(([0-9.]+)\))?\s*$")


def _split_line(text: str) -> dict[str, Any]:
    text = (text or "").strip()
    match = _LINE_RE.match(text)
    if not match:
        return {"line": text, "label": "", "score": None}
    score = match.group(2)
    return {
        "line": text,
        "label": match.group(1).upper(),
        "score": float(score) if score is not None else None,
    }


def _resolve_model_path(path_value: Optional[str]) -> Optional[str]:
    if not path_value:
        return path_value
    candidate = MODELS_DIR / Path(path_value).name
    if candidate.exists():
        return str(candidate)
    return path_value


def build_face_snapshot(pipeline: Any, running: bool, now: Optional[float] = None) -> dict[str, Any]:
    if now is None:
        now = time.time()

    if pipeline is None:
        return {
            "ready": False,
            "camera_running": running,
            "faces_detected": 0,
            "face_detected": False,
            "face_present": False,
            "au_score": None,
            "expression": "Neutral",
            "verdict": "Observing",
            "signal": "NEUTRAL",
            "score": None,
            "confidence": None,
            "status": "UNAVAILABLE",
            "deception": {"label": "WAITING", "score": None, "p_lie": None, "reasons": []},
            "emotion": {"label": "", "score": None, "line": ""},
            "fps": 0.0,
            "face_cues": {},
            "timestamp": now,
        }

    viz_data = getattr(pipeline, "_last_viz_data", {}) or {}
    faces = viz_data.get("faces", []) or []
    faces_detected = len(faces)
    face_detected = faces_detected > 0

    if face_detected:
        pipeline._last_face_detected_time = now
        face_present = True
    else:
        last_seen = getattr(pipeline, "_last_face_detected_time", None)
        face_present = bool(last_seen is not None and (now - last_seen) <= 1.0)

    deception_text = getattr(pipeline, "_last_deception_text", "") or ""
    reasons = list(getattr(pipeline, "_last_deception_reasons", []) or [])
    emotion_text = getattr(pipeline, "_last_emotion_text", "") or ""
    emo_time = getattr(pipeline, "_last_emotion_time", 0.0) or 0.0
    stored = getattr(pipeline, "_last_deception", {}) or {}
    latest = next(reversed(stored.values())) if stored else None

    deception = _split_line(deception_text)
    deception["reasons"] = reasons
    deception["comment"] = reasons[0] if reasons else ""
    deception["p_lie"] = None if latest is None else latest.get("p_lie")
    deception["model_label"] = None if latest is None else latest.get("label")

    pred_time = getattr(pipeline, "_last_prediction_time", 0.0) or 0.0
    is_pred_fresh = bool(pred_time > 0.0 and face_present and (now - pred_time) <= 4.5)
    deception["timestamp"] = float(pred_time) if is_pred_fresh else None
    if not is_pred_fresh:
        deception["label"] = "WAITING"
        deception["p_lie"] = None
        deception["model_label"] = None
        deception["reasons"] = ["Awaiting face detection"] if not face_present else ["Calibrating facial cues baseline..."]

    is_emo_fresh = bool(emo_time > 0.0 and face_present and (now - emo_time) <= 4.5)
    emotion_obj = _split_line(emotion_text) if is_emo_fresh else {"line": "", "label": "", "score": None}
    emotion_obj["timestamp"] = float(emo_time) if is_emo_fresh else None

    face_cues: dict[str, Any] = {}
    mean_au: Optional[float] = None
    if faces:
        p_face = faces[0]
        hp = p_face.get("head_pose")
        head_pose = None
        if hp is not None:
            head_pose = {
                "pitch": round(float(getattr(hp, "pitch", 0.0)), 1),
                "yaw": round(float(getattr(hp, "yaw", 0.0)), 1),
                "roll": round(float(getattr(hp, "roll", 0.0)), 1),
            }
        aus_dict = {k: round(float(v), 3) for k, v in list(p_face.get("action_units", {}).items())[:8]}
        if aus_dict:
            mean_au = round(sum(aus_dict.values()) / len(aus_dict), 3)
        face_cues = {
            "face_id": p_face.get("face_id", 0),
            "head_pose": head_pose,
            "action_units": aus_dict,
            "events": [
                {
                    "type": e.get("event_type", ""),
                    "intensity": round(float(e.get("intensity", 0.0)), 2),
                    "aus": e.get("involved_aus", []),
                }
                for e in (viz_data.get("events", []) or [])[-3:]
            ],
        }

    p_lie = deception.get("p_lie")
    score_val = float(p_lie) if p_lie is not None else mean_au
    expr_label = emotion_obj.get("label") or ("Neutral" if face_present else "Waiting")
    verdict = deception.get("label") or ("Observing" if face_present else "Waiting")
    ready_flag = bool(face_present and (is_pred_fresh or is_emo_fresh or mean_au is not None))

    return {
        "ready": ready_flag,
        "camera_running": running,
        "faces_detected": faces_detected,
        "face_detected": face_detected,
        "face_present": face_present,
        "au_score": mean_au,
        "expression": expr_label,
        "verdict": verdict,
        "signal": str(verdict).upper(),
        "score": round(score_val, 3) if score_val is not None else None,
        "confidence": float(emotion_obj["score"]) if emotion_obj.get("score") is not None else (0.75 if ready_flag else None),
        "status": "READY" if (ready_flag and score_val is not None) else "UNAVAILABLE",
        "deception": deception,
        "emotion": emotion_obj,
        "fps": round(float(getattr(pipeline, "_last_fps", 0.0)), 1),
        "face_cues": face_cues,
        "timestamp": now,
    }


class FaceWorker:
    name: str = "face"

    def __init__(self):
        self.pipeline: Any = None
        self._context: Optional[WorkerContext] = None
        self._pipeline_thread: Optional[threading.Thread] = None
        self._telemetry_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._status = "READY"
        self._error_message: Optional[str] = None
        self._last_fusion_emit = 0.0

    @property
    def latest_jpeg(self) -> Optional[bytes]:
        if self.pipeline is None:
            return None
        return getattr(self.pipeline, "_last_jpeg", None)

    def _build_pipeline(self) -> Any:
        if str(LEGACY_FACE_ROOT) not in sys.path:
            sys.path.insert(0, str(LEGACY_FACE_ROOT))
        os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

        from facial_cues.config.schema import load_config
        from facial_cues.pipeline.orchestrator import PipelineOrchestrator

        prev_cwd = os.getcwd()
        os.chdir(LEGACY_FACE_ROOT)
        try:
            config = load_config(None)
            config.capture.source = settings.face_camera_source
            config.deception.enabled = True
            config.visualization.enabled = True
            config.output.write_per_frame = False

            if hasattr(config, "ml_classifier"):
                config.ml_classifier.micro_model_path = _resolve_model_path(config.ml_classifier.micro_model_path)
                config.ml_classifier.macro_model_path = _resolve_model_path(config.ml_classifier.macro_model_path)
                config.ml_classifier.cnn_model_path = _resolve_model_path(config.ml_classifier.cnn_model_path)
                config.ml_classifier.affectnet_model_path = _resolve_model_path(config.ml_classifier.affectnet_model_path)
            if hasattr(config, "deception"):
                config.deception.model_path = _resolve_model_path(config.deception.model_path)
            if hasattr(config, "au_detection") and hasattr(config.au_detection, "model_path"):
                config.au_detection.model_path = _resolve_model_path(config.au_detection.model_path)

            pipeline = PipelineOrchestrator(config)
            pipeline.initialize()
            return pipeline
        finally:
            os.chdir(prev_cwd)

    def _run_pipeline(self) -> None:
        if self.pipeline is None:
            return
        logger.info("Full PipelineOrchestrator camera loop started.")
        try:
            self.pipeline.run(visualize=True, show_gui_window=False)
        except Exception as exc:
            logger.exception("PipelineOrchestrator loop stopped with error: %s", exc)
            self._status = "FAILED"
            self._error_message = str(exc)
            if self._context:
                event_bus.publish_threadsafe(
                    EventEnvelope.create(
                        "worker_error",
                        self._context.session_id,
                        {"worker": "face", "message": str(exc)},
                    )
                )
        finally:
            logger.info("Full PipelineOrchestrator camera loop exited.")

    def _run_telemetry(self) -> None:
        while not self._stop_event.is_set():
            if self._context and self.pipeline is not None:
                running = bool(self._pipeline_thread and self._pipeline_thread.is_alive())
                snap = build_face_snapshot(self.pipeline, running)
                event_bus.publish_threadsafe(
                    EventEnvelope.create("face_observation", self._context.session_id, snap)
                )
                now = time.monotonic()
                if snap.get("status") == "READY" and snap.get("score") is not None and (now - self._last_fusion_emit) >= 5.0:
                    self._last_fusion_emit = now
                    try:
                        self._persist_and_fuse_sync(self._context.session_id, snap)
                    except Exception as fuse_err:
                        logger.debug("Periodic face fusion skipped: %s", fuse_err)
            time.sleep(1.0)

    def _start_threads(self) -> None:
        self._stop_event.clear()
        if self.pipeline is None:
            self.pipeline = self._build_pipeline()
        if self._pipeline_thread is None or not self._pipeline_thread.is_alive():
            self._pipeline_thread = threading.Thread(
                target=self._run_pipeline, daemon=True, name="facial-cues-pipeline"
            )
            self._pipeline_thread.start()
        if self._telemetry_thread is None or not self._telemetry_thread.is_alive():
            self._telemetry_thread = threading.Thread(
                target=self._run_telemetry, daemon=True, name="facial-cues-telemetry"
            )
            self._telemetry_thread.start()

    def _stop_threads(self) -> None:
        self._stop_event.set()
        if self.pipeline is not None:
            self.pipeline._is_running = False
            try:
                self.pipeline.shutdown()
            except Exception as exc:
                logger.debug("Pipeline shutdown note: %s", exc)
        if self._pipeline_thread and self._pipeline_thread.is_alive():
            self._pipeline_thread.join(timeout=3.0)
        if self._telemetry_thread and self._telemetry_thread.is_alive():
            self._telemetry_thread.join(timeout=2.0)
        self._pipeline_thread = None
        self._telemetry_thread = None

    async def start(self, context: WorkerContext) -> WorkerStartResult:
        self._context = context
        try:
            self._start_threads()
            self._status = "READY"
            self._error_message = None
            return WorkerStartResult(status="READY")
        except Exception as exc:
            self._status = "FAILED"
            self._error_message = str(exc)
            logger.exception("FaceWorker failed to start: %s", exc)
            return WorkerStartResult(status="FAILED", message=str(exc))

    async def pause(self) -> None:
        self._stop_threads()
        self._status = "PAUSED"

    async def resume(self) -> WorkerStartResult:
        try:
            self.pipeline = None
            self._start_threads()
            self._status = "READY"
            return WorkerStartResult(status="READY")
        except Exception as exc:
            self._status = "FAILED"
            self._error_message = str(exc)
            return WorkerStartResult(status="FAILED", message=str(exc))

    async def stop(self) -> None:
        await self.pause()
        self.pipeline = None
        self._status = "STOPPED"

    async def drain(self, timeout_seconds: float) -> None:
        await self.stop()

    def health(self) -> WorkerHealth:
        return WorkerHealth(status=self._status, message=self._error_message)

    @staticmethod
    def _persist_and_fuse_sync(session_id: str, observation: dict) -> None:
        from sqlalchemy import select, desc, text
        from app.db.models import ModalityObservation

        db = SessionLocal()
        try:
            repo = Repository(db)
            repo.add_modality_observation(session_id, "face", json.dumps(observation))

            def _latest(modality: str):
                row = db.scalar(
                    select(ModalityObservation)
                    .where(
                        ModalityObservation.session_id == session_id,
                        ModalityObservation.modality == modality,
                    )
                    .order_by(desc(text("rowid")))
                    .limit(1)
                )
                return json.loads(row.payload_json) if row and row.payload_json else None

            snapshot = FusionAdapter().normalize(
                session_id=session_id,
                face=observation,
                voice=_latest("voice"),
                evidence=_latest("evidence"),
            )
            repo.add_fusion_snapshot(session_id, snapshot.model_dump_json())
            event_bus.publish_threadsafe(
                EventEnvelope.create("fusion_snapshot", session_id, snapshot.model_dump())
            )
        finally:
            db.close()
