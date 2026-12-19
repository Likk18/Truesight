from app.db.repositories import Repository
from app.domain.contracts import SubjectCreate, SubjectUpdate


class SubjectService:
    def __init__(self, repository: Repository):
        self.repository = repository

    def create(self, payload: SubjectCreate):
        return self.repository.create_subject(**payload.model_dump())

    def list(self):
        return self.repository.list_subjects()

    def update(self, subject_id: str, payload: SubjectUpdate):
        return self.repository.update_subject(subject_id, **payload.model_dump(exclude_unset=True))

    def delete(self, subject_id: str):
        return self.repository.delete_subject(subject_id)
