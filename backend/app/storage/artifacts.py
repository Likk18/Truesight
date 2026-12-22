from pathlib import Path
import shutil
import uuid


class ArtifactStore:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve(self, relative: str | Path) -> Path:
        candidate = (self.root / relative).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise ValueError("Artifact path escapes data directory")
        return candidate

    def new_document_path(self, case_id: str, document_id: str | None = None) -> Path:
        identifier = document_id or str(uuid.uuid4())
        path = self.resolve(Path("uploads") / case_id / f"{identifier}.pdf")
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def delete_case_index(self, case_id: str) -> None:
        path = self.resolve(Path("indexes") / case_id)
        if path.exists():
            shutil.rmtree(path)

    def case_index_dir(self, case_id: str) -> Path:
        return self.resolve(Path("indexes") / case_id)

    def ensure_case_index_dir(self, case_id: str) -> Path:
        path = self.case_index_dir(case_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def delete_case_tree(self, case_id: str) -> None:
        for relative in (Path("uploads") / case_id, Path("indexes") / case_id):
            path = self.resolve(relative)
            if path.exists():
                shutil.rmtree(path)

    def write_text(self, relative_path: str | Path, text: str) -> Path:
        path = self.resolve(relative_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def exists(self, relative_path: str | Path) -> bool:
        return self.resolve(relative_path).exists()
