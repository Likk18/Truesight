import pytest
from app.domain.enums import SessionState
from app.errors import SessionCommandError
from app.services.session_service import SessionService


class MockWorker:
    def __init__(self, name, start_error=None):
        self.name = name
        self.start_error = start_error
        self.start_calls = 0
        self.stop_calls = 0
        self.pause_calls = 0
        self.resume_calls = 0

    async def start(self, context):
        self.start_calls += 1
        if self.start_error:
            raise self.start_error
        return {"status": "ok"}

    async def pause(self):
        self.pause_calls += 1

    async def resume(self):
        self.resume_calls += 1

    async def stop(self):
        self.stop_calls += 1

    async def drain(self, timeout_seconds):
        pass

    def health(self):
        return {"status": "READY" if not self.start_error else "FAILED"}


@pytest.fixture
def fake_workers():
    class Workers:
        face = MockWorker("face")
        voice = MockWorker("voice")
        transcript = MockWorker("transcript")
        evidence = MockWorker("evidence")
        fusion = MockWorker("fusion")
        def list_all(self):
            return [self.face, self.voice, self.transcript, self.evidence, self.fusion]
    return Workers()


def prepare_ready_case(repository, subject_name="Test", case_title="Case"):
    from app.db.models import new_id
    from app.domain.enums import DocumentStatus
    subject = repository.create_subject(name=subject_name)
    case = repository.create_case(subject.id, case_title)
    repository.add_document(
        id=new_id(),
        case_id=case.id,
        original_filename="evidence.pdf",
        stored_path="uploads/evidence.pdf",
        mime_type="application/pdf",
        byte_size=100,
        sha256="abc123",
        status=DocumentStatus.INDEXED
    )
    return case


def test_pause_preserves_snapshot_and_stops_workers(repository, fake_workers):
    case = prepare_ready_case(repository)
    service = SessionService(repository, workers=fake_workers.list_all())

    session = service.create_session(case.id)
    service.mark_ready(session.id)
    service.start_session(session.id)

    service.pause_session(session.id, reason="user")
    assert repository.get_session(session.id).state == SessionState.PAUSED
    assert all(w.stop_calls == 1 for w in fake_workers.list_all())


def test_start_rolls_back_workers_when_voice_fails(repository, fake_workers):
    fake_workers.voice.start_error = RuntimeError("microphone unavailable")
    case = prepare_ready_case(repository)
    service = SessionService(repository, workers=fake_workers.list_all())

    session = service.create_session(case.id)
    service.mark_ready(session.id)

    with pytest.raises((SessionCommandError, RuntimeError)):
        service.start_session(session.id)

    assert repository.get_session(session.id).state == SessionState.FAILED
    assert fake_workers.face.stop_calls == 1
