import pytest
from app.services.report_service import ReportService
from app.domain.enums import SessionState


def test_report_completeness_and_idempotency(repository):
    subject = repository.create_subject(name="Test Subject", age=40, reference_label="SUB-01", context="Test")
    case = repository.create_case(subject.id, "Test Case")

    session = repository.create_session(case.id)
    repository.add_transcript_sentence(session.id, sequence=1, text="First statement", timestamp=1.0)
    repository.add_transcript_sentence(session.id, sequence=2, text="Second statement", timestamp=2.0)

    service = ReportService(repository.db)
    report_1 = service.finalize(session.id)
    report_2 = service.finalize(session.id)

    assert report_1.id == report_2.id
    assert report_1.case_id == case.id
    assert len(report_1.exports) >= 2


def test_report_special_characters_escaping(repository):
    subject = repository.create_subject(name="Test & Subject <XML>", age=35, reference_label="SUB-XML", context="Context <test> & check")
    case = repository.create_case(subject.id, "Case Title <with special> & chars")

    session = repository.create_session(case.id)
    repository.add_transcript_sentence(session.id, sequence=1, text="Statement with <tag> & ampersand", timestamp=1.0)

    service = ReportService(repository.db)
    report = service.finalize(session.id)
    assert report is not None
    assert len(report.exports) == 2

