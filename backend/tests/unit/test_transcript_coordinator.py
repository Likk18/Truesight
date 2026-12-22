import pytest
from app.workers.transcript_coordinator import TranscriptCoordinator


def test_finalized_sentence_is_chronological_and_idempotent():
    coordinator = TranscriptCoordinator()
    first = coordinator.finalize("session-1", "First sentence", timestamp=10.0)
    duplicate = coordinator.finalize("session-1", "First sentence", timestamp=10.0)

    assert first.sequence == 1
    assert duplicate.id == first.id

    second = coordinator.finalize("session-1", "Second sentence", timestamp=12.0)
    assert second.sequence == 2
    assert second.id != first.id
