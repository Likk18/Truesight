import sys
from pathlib import Path
import cv2
import time
import logging
from pydantic import BaseModel
from typing import Optional, Any

LEGACY_FACE_PATH = Path(__file__).resolve().parent.parent / "legacy" / "face"
if str(LEGACY_FACE_PATH) not in sys.path:
    sys.path.insert(0, str(LEGACY_FACE_PATH))

logger = logging.getLogger(__name__)

try:
    from facial_cues.config.schema import load_config, PipelineConfig
    from facial_cues.pipeline.orchestrator import PipelineOrchestrator
    LEGACY_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Legacy face pipeline modules could not be imported: {e}")
    LEGACY_AVAILABLE = False


class FaceFrame(BaseModel):
    session_id: str
    timestamp: float
    jpeg_bytes: bytes
    observation: dict[str, Any] = {}


class FaceAdapter:
    def __init__(self, camera_source: int | str = 0):
        self.camera_source = camera_source
        self.cap: Optional[cv2.VideoCapture] = None
        self._is_running = False
        self.session_id: Optional[str] = None
        self.orchestrator: Optional[Any] = None

    @property
    def is_running(self) -> bool:
        return self._is_running

    def start(self, session_id: str) -> None:
        self.session_id = session_id
        self.cap = cv2.VideoCapture(self.camera_source)
        if not self.cap or not self.cap.isOpened():
            self._is_running = False
            raise RuntimeError(f"Could not open video source {self.camera_source}")

        if LEGACY_AVAILABLE:
            try:
                config = load_config()
                models_dir = LEGACY_FACE_PATH / "models"
                if hasattr(config, "ml_classifier"):
                    if config.ml_classifier.micro_model_path:
                        config.ml_classifier.micro_model_path = str(models_dir / Path(config.ml_classifier.micro_model_path).name)
                    if config.ml_classifier.macro_model_path:
                        config.ml_classifier.macro_model_path = str(models_dir / Path(config.ml_classifier.macro_model_path).name)
                    if config.ml_classifier.cnn_model_path:
                        config.ml_classifier.cnn_model_path = str(models_dir / Path(config.ml_classifier.cnn_model_path).name)
                    if config.ml_classifier.affectnet_model_path:
                        config.ml_classifier.affectnet_model_path = str(models_dir / Path(config.ml_classifier.affectnet_model_path).name)
                if hasattr(config, "deception") and config.deception.model_path:
                    config.deception.model_path = str(models_dir / Path(config.deception.model_path).name)
                    config.deception.enabled = False  # Avoid pickling/sklearn version issues across test environments

                self.orchestrator = PipelineOrchestrator(config)
                self.orchestrator.initialize()
                fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
                if fps <= 0:
                    fps = 30.0
                from facial_cues.temporal_spotting.expression_spotter import ExpressionSpotter
                self.orchestrator.expression_spotter = ExpressionSpotter(config.temporal_spotting, fps=fps)
                logger.info("PipelineOrchestrator constructed and initialized successfully.")
            except Exception as e:
                logger.warning(f"Failed to initialize PipelineOrchestrator with full models, falling back: {e}")
                try:
                    config = load_config()
                    config.ml_classifier.enabled = False
                    config.deception.enabled = False
                    self.orchestrator = PipelineOrchestrator(config)
                    self.orchestrator.initialize()
                    fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
                    if fps <= 0:
                        fps = 30.0
                    from facial_cues.temporal_spotting.expression_spotter import ExpressionSpotter
                    self.orchestrator.expression_spotter = ExpressionSpotter(config.temporal_spotting, fps=fps)
                    logger.info("PipelineOrchestrator constructed without ML models.")
                except Exception as e2:
                    logger.warning(f"PipelineOrchestrator fallback also failed: {e2}")
                    self.orchestrator = None

        self._is_running = True
        logger.info(f"FaceAdapter started for session {session_id}")

    def pause(self) -> None:
        self._is_running = False
        if self.cap:
            self.cap.release()
            self.cap = None
        logger.info("FaceAdapter paused")

    def resume(self) -> None:
        if not self.cap or not self.cap.isOpened():
            self.cap = cv2.VideoCapture(self.camera_source)
        self._is_running = bool(self.cap and self.cap.isOpened())
        logger.info("FaceAdapter resumed")

    def stop(self) -> None:
        self.pause()
        self.session_id = None
        self.orchestrator = None
        logger.info("FaceAdapter stopped")

    def read_frame(self) -> Optional[FaceFrame]:
        if not self._is_running or not self.cap:
            return None

        ret, frame = self.cap.read()
        if not ret or frame is None:
            return None

        timestamp = time.time()
        timestamp_ms = timestamp * 1000.0

        observation: dict[str, Any] = {
            "timestamp": timestamp,
            "session_id": self.session_id,
            "face_detected": False,
            "au_score": None,
            "expression": "Neutral",
            "verdict": "Observing",
            "signal": "NEUTRAL",
            "score": None,
            "confidence": None,
            "status": "UNAVAILABLE",
            "emotions": {},
        }

        if self.orchestrator is not None:
            try:
                frame_output, viz_data = self.orchestrator.process_frame(frame, timestamp_ms)
                faces = frame_output.get("faces", []) if isinstance(frame_output, dict) else []
                if faces:
                    primary_face = faces[0]
                    aus = primary_face.get("aus", {}) or {}
                    au_vals = [float(v) for v in aus.values() if isinstance(v, (int, float))]
                    mean_au = round(sum(au_vals) / len(au_vals), 3) if au_vals else 0.0

                    expr = primary_face.get("expression") or {}
                    expr_label = expr.get("label") if isinstance(expr, dict) else None
                    expr_conf = expr.get("confidence") if isinstance(expr, dict) else None
                    deception = primary_face.get("deception") or {}
                    dec_prob = deception.get("probability") if isinstance(deception, dict) else None

                    score_val = float(dec_prob) if dec_prob is not None else min(max(mean_au, 0.0), 1.0)
                    observation.update({
                        "face_detected": True,
                        "au_score": mean_au,
                        "expression": (expr_label or "Neutral").title(),
                        "verdict": "Elevated Cues" if score_val >= 0.55 else "Baseline",
                        "signal": (expr_label or "NEUTRAL").upper(),
                        "score": round(score_val, 3),
                        "confidence": round(float(expr_conf), 3) if expr_conf is not None else 0.75,
                        "status": "READY",
                        "emotions": expr if isinstance(expr, dict) else {},
                    })

                    # Draw subtle bounding box + expression label on the MJPEG frame
                    bbox = primary_face.get("bbox")
                    if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
                        x1, y1, x2, y2 = [int(v) for v in bbox]
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (186, 98, 69), 2)
                        label_text = f"{observation['expression']} | AU {mean_au:.2f}"
                        cv2.putText(
                            frame,
                            label_text,
                            (x1, max(y1 - 10, 20)),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.55,
                            (255, 253, 249),
                            2,
                            cv2.LINE_AA,
                        )
            except Exception as e:
                logger.error(f"Error processing frame through PipelineOrchestrator: {e}")

        success, encoded = cv2.imencode(".jpg", frame)
        if not success:
            return None

        jpeg_bytes = encoded.tobytes()

        return FaceFrame(
            session_id=self.session_id or "unknown",
            timestamp=timestamp,
            jpeg_bytes=jpeg_bytes,
            observation=observation,
        )
