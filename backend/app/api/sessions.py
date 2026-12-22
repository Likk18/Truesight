import asyncio
import logging
import os
from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.config import settings
from app.db.engine import get_db
from app.db.repositories import Repository
from app.domain.contracts import SessionRead, ReportRead
from app.services.session_service import SessionService
from app.workers.voice_worker import VoiceWorker
from app.workers.transcript_coordinator import TranscriptCoordinator
from app.workers.evidence_worker import EvidenceWorker
from app.workers.fusion_coordinator import FusionCoordinator
from app.workers.events import event_bus, EventEnvelope
from app.db.models import TranscriptSentence
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["sessions"])

transcript_coordinator = TranscriptCoordinator()
voice_worker = VoiceWorker()
_voice_signal_history: dict[str, dict[str, list[dict[str, float]]]] = defaultdict(
    lambda: {"Pitch Variability": [], "Jitter": [], "Shimmer": []}
)


_gemini_client_cache = None


def _get_gemini_client():
    global _gemini_client_cache
    api_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "test-key":
        return None
    if _gemini_client_cache is None:
        from google import genai
        _gemini_client_cache = genai.Client(api_key=api_key)
    return _gemini_client_cache


def _transcribe_wav_gemini(audio_bytes: bytes) -> str:
    client = _get_gemini_client()
    if client is None:
        return ""
    try:
        from google.genai import types

        response = client.models.generate_content(
            model=settings.gemini_text_model,
            contents=[
                "Transcribe only clear spoken words in this audio verbatim. "
                "Return an empty string if the audio contains only silence, background noise, breathing, or unintelligible sounds. "
                "Never output tags like <noise> or [silence].",
                types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"),
            ],
        )
        text = (response.text or "").strip()
        lower = text.lower()
        if lower in {"", "<noise>", "[noise]", "<silence>", "[silence]", "none", "n/a"}:
            return ""
        return text
    except Exception as exc:
        logger.warning("Gemini audio transcription failed: %s", exc)
        return ""


def _is_meaningful_statement(text: str) -> bool:
    import re
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", "", (text or "").lower()).strip()
    if not cleaned:
        return False
    words = [w for w in cleaned.split() if w]
    fillers = {"ok", "okay", "uh", "uhh", "um", "umm", "hmm", "hm", "ah", "ahh", "yeah", "yes", "no", "hey", "hi", "hello", "noise", "silence"}
    meaningful = [w for w in words if w not in fillers]
    return len(words) >= 3 and len(meaningful) >= 1


def get_repository(db: Session = Depends(get_db)) -> Repository:
    return Repository(db)


class TranscriptSubmitRequest(BaseModel):
    text: str
    timestamp: float = 0.0


class TranscriptCurrentRequest(BaseModel):
    text: str


@router.post("/cases/{case_id}/sessions", response_model=SessionRead)
def create_session(case_id: str, repository: Repository = Depends(get_repository)):
    service = SessionService(repository)
    return service.create_session(case_id)


@router.get("/sessions/active", response_model=SessionRead)
def get_active_session(repository: Repository = Depends(get_repository)):
    session = repository.get_active_session()
    if not session:
        raise HTTPException(status_code=404, detail="No active session found")
    return session


@router.get("/sessions/{session_id}/timeline")
def get_session_timeline(session_id: str, repository: Repository = Depends(get_repository)):
    session = repository.get_session(session_id)
    events = sorted(session.events, key=lambda ev: ev.created_at)
    items = []
    for ev in reversed(events[-50:]):
        ev_type = (ev.event_type or "EVENT").replace("SESSION_", "")
        desc = ev.payload_json or ev.event_type
        if desc and desc.startswith("{"):
            try:
                import json as _json
                p = _json.loads(desc)
                if ev.event_type == "transcript_finalized":
                    desc = f'Sentence #{p.get("sequence", "?")}: "{p.get("text", "")}"'
                elif ev.event_type == "voice_observation":
                    desc = f'Voice window analyzed — {p.get("verdict", "Evaluated")} ({p.get("quality_status", "")})'
                else:
                    desc = p.get("message") or p.get("description") or ev.event_type
            except Exception:
                pass
        items.append({
            "id": ev.id,
            "timestamp": ev.created_at.timestamp() if ev.created_at else 0,
            "type": ev_type,
            "description": str(desc)[:240],
        })
    return {"session_id": session.id, "events": items}


@router.get("/sessions/{session_id}", response_model=SessionRead)
def get_session(session_id: str, repository: Repository = Depends(get_repository)):
    return repository.get_session(session_id)


@router.post("/sessions/{session_id}/start", response_model=SessionRead)
def start_session(session_id: str, repository: Repository = Depends(get_repository)):
    service = SessionService(repository)
    return service.start_session(session_id)


@router.post("/sessions/{session_id}/pause", response_model=SessionRead)
def pause_session(session_id: str, repository: Repository = Depends(get_repository)):
    service = SessionService(repository)
    return service.pause_session(session_id)


@router.post("/sessions/{session_id}/resume", response_model=SessionRead)
def resume_session(session_id: str, repository: Repository = Depends(get_repository)):
    service = SessionService(repository)
    return service.resume_session(session_id)


@router.post("/sessions/{session_id}/end", response_model=ReportRead)
def end_session(session_id: str, repository: Repository = Depends(get_repository)):
    service = SessionService(repository)
    return service.finalize_session(session_id)


@router.post("/sessions/{session_id}/voice/audio")
async def submit_voice_audio(
    session_id: str,
    file: UploadFile = File(...),
    start_seconds: float = Form(0.0),
    db: Session = Depends(get_db),
    repository: Repository = Depends(get_repository),
):
    session_record = repository.get_session(session_id)
    audio_bytes = await file.read()
    filename = file.filename or "audio.wav"
    # Run acoustic voice analysis and Gemini transcription IN PARALLEL to cut latency
    voice_task = asyncio.to_thread(
        voice_worker.submit_audio,
        session_id=session_id,
        audio_bytes=audio_bytes,
        session_state=session_record.state,
        filename=filename,
        start_seconds=start_seconds,
        db=None,
    )
    transcribe_task = (
        asyncio.to_thread(_transcribe_wav_gemini, audio_bytes)
        if session_record.state == "LIVE"
        else asyncio.sleep(0, result="")
    )
    result, transcript_text = await asyncio.gather(voice_task, transcribe_task)

    if result.get("accepted") and result.get("observation"):
        import json as _json
        payload_str = _json.dumps(result["observation"])
        repository.add_modality_observation(session_id, "voice", payload_str)
        repository.log_session_event(session_id, "voice_observation", payload_str)
    if not result.get("accepted"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result,
        )

    obs = result.get("observation") or {}
    await event_bus.publish(EventEnvelope.create("voice_observation", session_id, obs))

    features = obs.get("acoustic_features") or {}
    if features:
        ts_label = round(start_seconds, 1)
        hist = _voice_signal_history[session_id]
        hist["Pitch Variability"].append({"timestamp": ts_label, "value": round(float(features.get("pitch_std", 0.0)), 3)})
        hist["Jitter"].append({"timestamp": ts_label, "value": round(float(features.get("jitter_local", 0.0)), 5)})
        hist["Shimmer"].append({"timestamp": ts_label, "value": round(float(features.get("shimmer_local", 0.0)), 4)})
        for key in hist:
            hist[key] = hist[key][-30:]
        await event_bus.publish(EventEnvelope.create("voice_signal_window", session_id, dict(hist)))

    await FusionCoordinator(db).update_and_publish(session_id)

    if obs.get("speech_detected") and transcript_text and _is_meaningful_statement(transcript_text):
        await event_bus.publish(
            EventEnvelope.create("transcript_current", session_id, {"text": transcript_text, "timestamp": start_seconds})
        )
        sentence = transcript_coordinator.finalize(
            session_id=session_id,
            text=transcript_text,
            timestamp=start_seconds,
            db=db,
        )
        await event_bus.publish(
            EventEnvelope.create("transcript_finalized", session_id, sentence.model_dump())
        )
        # Dispatch evidence analysis in background so transcript & audio upload return immediately
        async def _eval_bg(sid: str, sent_id: str, txt: str):
            from app.db.engine import SessionLocal
            bg_db = SessionLocal()
            try:
                await EvidenceWorker(bg_db).evaluate_sentence(sid, sent_id, txt)
            except Exception as bg_err:
                logger.warning("Background evidence evaluation failed: %s", bg_err)
            finally:
                bg_db.close()

        asyncio.create_task(_eval_bg(session_id, sentence.id, sentence.text))

    return result


@router.post("/sessions/{session_id}/transcript/current")
async def post_transcript_current(
    session_id: str,
    body: TranscriptCurrentRequest,
    repository: Repository = Depends(get_repository),
):
    repository.get_session(session_id)
    res = transcript_coordinator.current(session_id, body.text)
    await event_bus.publish(EventEnvelope.create("transcript_current", session_id, {"text": body.text}))
    return res


@router.post("/sessions/{session_id}/transcript/finalize")
async def post_transcript_finalize(
    session_id: str,
    body: TranscriptSubmitRequest,
    db: Session = Depends(get_db),
    repository: Repository = Depends(get_repository),
):
    repository.get_session(session_id)
    sentence = transcript_coordinator.finalize(
        session_id=session_id,
        text=body.text,
        timestamp=body.timestamp,
        db=db,
    )
    await event_bus.publish(EventEnvelope.create("transcript_current", session_id, {"text": body.text, "timestamp": body.timestamp}))
    await event_bus.publish(EventEnvelope.create("transcript_finalized", session_id, sentence.model_dump()))
    worker = EvidenceWorker(db)
    await worker.evaluate_sentence(session_id, sentence.id, sentence.text)
    updated = repository.db.get(TranscriptSentence, sentence.id) or sentence
    return updated


@router.get("/sessions/{session_id}/transcript")
def get_session_transcript(
    session_id: str,
    db: Session = Depends(get_db),
    repository: Repository = Depends(get_repository),
):
    repository.get_session(session_id)
    sentences = transcript_coordinator.get_sentences(session_id, db=db)
    return {
        "session_id": session_id,
        "current": transcript_coordinator.get_current(session_id),
        "sentences": [s.model_dump() for s in sentences],
    }
