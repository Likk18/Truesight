from app.services.case_service import CaseService


def test_case_copies_subject_details_at_creation(repository):
    subject = repository.create_subject(name="Asha Rao", age=34, reference_label="SR-01", context="Witness")
    case = CaseService(repository).create_case(subject.id, "Interview 01")
    repository.update_subject(subject.id, name="Changed Name", age=35)

    snapshot = repository.get_case_snapshot(case.id)
    assert snapshot.name == "Asha Rao"
    assert snapshot.age == 34
    assert snapshot.reference_label == "SR-01"
    assert snapshot.context == "Witness"


def test_delete_subject_with_cases_is_rejected(repository):
    subject = repository.create_subject(name="Asha Rao")
    CaseService(repository).create_case(subject.id, "Interview 01")

    from app.errors import ConflictError
    import pytest

    with pytest.raises(ConflictError):
        repository.delete_subject(subject.id)
