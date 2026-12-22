import pytest
from app.inference.voice_adapter import VoiceAdapter, VoiceObservation


def test_voice_adapter_initialization_and_analysis_stub():
    adapter = VoiceAdapter()
    assert adapter is not None
    # Test with fake/empty audio bytes
    obs = adapter.analyze_audio(b"fake_audio_bytes", "test.wav", "session-1", 0.0)
    assert isinstance(obs, VoiceObservation)
    assert obs.session_id == "session-1"
    assert isinstance(obs.speech_detected, bool)
