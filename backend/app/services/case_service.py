from app.db.repositories import Repository
from app.domain.contracts import CaseCreate
from app.storage.artifacts import ArtifactStore


class CaseService:
    def __init__(self, repository: Repository, store: ArtifactStore | None = None):
        self.repository = repository
        self.store = store

    def create_case(self, subject_id: str, title: str):
        return self.repository.create_case(subject_id, title)

    def create(self, payload: CaseCreate):
        return self.create_case(payload.subject_id, payload.title)

    def list(self):
        return self.repository.list_cases()

    def get(self, case_id: str):
        return self.repository.get_case(case_id)

    def get_snapshot(self, case_id: str):
        return self.repository.get_case_snapshot(case_id)

    def delete(self, case_id: str):
        case = self.repository.get_case(case_id)
        paths = [document.stored_path for document in case.documents]
        result = self.repository.delete_case(case_id)
        if self.store:
            for path in paths:
                self.store.resolve(path).unlink(missing_ok=True)
            self.store.delete_case_tree(case_id)
        return result
