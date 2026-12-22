import pytest
from app.services.readiness_service import ReadinessService
from app.domain.readiness import ReadinessReport


def test_readiness_service_blocks_unindexed_case(repository):
    subject = repository.create_subject(name="Test Subject", age=30)
    case = repository.create_case(subject.id, "Test Case")

    service = ReadinessService(repository)
    report = service.evaluate_case(case.id)

    assert report.can_start is False
    assert "case_corpus" in report.checks
    assert report.checks["case_corpus"].status != "READY"
