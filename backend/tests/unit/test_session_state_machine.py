import pytest
from app.domain.enums import SessionState, DocumentStatus
from app.errors import SessionCommandError
from app.services.session_service import SessionService
from app.db.repositories import Repository
from app.db.models import new_id


def prepare_ready_case(repository, subject_name="Test Subject", case_title="Test Case"):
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


def test_session_state_transitions_valid(repository):
    case = prepare_ready_case(repository)

    service = SessionService(repository)
    session = service.create_session(case.id)

    assert session.state == SessionState.PREPARING

    session = service.mark_ready(session.id)
    assert session.state == SessionState.READY

    # Starting/Live/Paused/Resumed/Finalizing/Completed
    session = service.start_session(session.id)
    assert session.state == SessionState.LIVE

    session = service.pause_session(session.id, reason="user")
    assert session.state == SessionState.PAUSED

    session = service.resume_session(session.id)
    assert session.state == SessionState.LIVE

    service.finalize_session(session.id)
    final_session = service.get_session(session.id)
    assert final_session.state in (SessionState.COMPLETED, SessionState.FINALIZING)


def test_invalid_state_transition_raises_error(repository):
    subject = repository.create_subject(name="Test Subject")
    case = repository.create_case(subject.id, "Test Case")

    service = SessionService(repository)
    session = service.create_session(case.id)

    # Cannot pause directly from PREPARING
    with pytest.raises(SessionCommandError):
        service.pause_session(session.id)


def test_start_session_requires_readiness(repository):
    subject = repository.create_subject(name="Test Subject")
    case = repository.create_case(subject.id, "Test Case") # No documents -> not ready

    service = SessionService(repository)
    session = service.create_session(case.id)
    service.mark_ready(session.id)

    with pytest.raises(SessionCommandError):
        service.start_session(session.id)


def test_idempotent_end_on_completed(repository):
    case = prepare_ready_case(repository)

    service = SessionService(repository)
    session = service.create_session(case.id)
    service.mark_ready(session.id)
    service.start_session(session.id)
    rep1 = service.finalize_session(session.id)
    rep2 = service.finalize_session(session.id)
    assert rep1.id == rep2.id
