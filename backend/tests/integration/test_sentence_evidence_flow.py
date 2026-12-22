import pytest
from app.db.repositories import Repository
from app.workers.transcript_coordinator import TranscriptCoordinator
from app.workers.evidence_worker import EvidenceWorker

def test_finalized_sentence_triggers_evidence_processing(repository: Repository):
    db = repository.db
    subject = repository.create_subject(name="Test Subject")
    case = repository.create_case(subject.id, "Test Case")
    session = repository.create_session(case.id)

    coordinator = TranscriptCoordinator()
    sentence = coordinator.finalize(session.id, "The suspect claimed they were at home.", 10.5, db=db)
    assert sentence.id is not None
    assert sentence.evidence_status == "PENDING"


@pytest.mark.anyio
async def test_evidence_worker_evaluates_sentence_and_updates_fusion(repository: Repository):
    db = repository.db
    subject = repository.create_subject(name="Test Subject")
    case = repository.create_case(subject.id, "Test Case")
    session = repository.create_session(case.id)

    coordinator = TranscriptCoordinator()
    sentence = coordinator.finalize(session.id, "The suspect stated they were not present.", 5.0, db=db)

    worker = EvidenceWorker(db)
    finding = await worker.evaluate_sentence(session.id, sentence.id, sentence.text)
    assert finding is not None
    assert "status" in finding
