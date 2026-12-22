from __future__ import annotations

import logging
import json
from typing import Any, Dict
from sqlalchemy.orm import Session
from app.inference.voice_adapter import VoiceAdapter
from app.domain.enums import SessionState
from app.db.repositories import Repository

logger = logging.getLogger(__name__)


class VoiceWorker:
    def __init__(self, adapter: VoiceAdapter | None = None):
        self.adapter = adapter or VoiceAdapter()

    def submit_audio(
        self, session_id: str, audio_bytes: bytes, session_state: SessionState, filename: str = "audio.wav", start_seconds: float = 0.0, db: Session | None = None
    ) -> Dict[str, Any]:
        if session_state != SessionState.LIVE:
            return {
                "accepted": False,
                "reason": "SESSION_NOT_LIVE",
                "message": f"Cannot submit audio when session state is {session_state}."
            }

        try:
            observation = self.adapter.analyze_audio(audio_bytes, filename, session_id, start_seconds)

            if db is not None:
                repo = Repository(db)
                payload_str = observation.model_dump_json()
                repo.add_observation(session_id=session_id, modality="voice", payload_json=payload_str)
                repo.log_session_event(session_id=session_id, event_type="voice_observation", payload=payload_str)

            return {
                "accepted": True,
                "observation": observation.model_dump(),
            }
        except Exception as e:
            logger.exception("Voice worker analysis failed: %s", e)
            return {
                "accepted": False,
                "reason": "ANALYSIS_ERROR",
                "message": str(e),
            }
