import pytest
from app.workers.voice_worker import VoiceWorker
from app.domain.enums import SessionState


def test_voice_worker_rejects_audio_for_non_live_sessions():
    worker = VoiceWorker()
    result = worker.submit_audio("session-1", b"audio", SessionState.PREPARING)
    assert result["accepted"] is False
    assert result["reason"] == "SESSION_NOT_LIVE"
