import pytest
import sys
from pathlib import Path
import numpy as np

LEGACY_EVIDENCE_DIR = Path(__file__).resolve().parent.parent / "legacy" / "evidence"
if str(LEGACY_EVIDENCE_DIR) not in sys.path:
    sys.path.insert(0, str(LEGACY_EVIDENCE_DIR))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.db.repositories import Repository
import app.db.models


@pytest.fixture(autouse=True)
def mock_gemini_and_groq(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    def fake_embed(texts, task_type):
        if not texts:
            return np.empty((0, 768), dtype=np.float32)
        arr = np.ones((len(texts), 768), dtype=np.float32)
        return arr / np.linalg.norm(arr, axis=1, keepdims=True)

    def fake_build_index(chunks):
        if not chunks:
            raise ValueError("No text chunks")
        arr = np.ones((len(chunks), 768), dtype=np.float32)
        embeddings = arr / np.linalg.norm(arr, axis=1, keepdims=True)
        return embeddings, embeddings

    import rag
    monkeypatch.setattr(rag, "_embed", fake_embed)
    monkeypatch.setattr(rag, "build_index", fake_build_index)


@pytest.fixture
def repository():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield Repository(db)


@pytest.fixture
def client(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    yield TestClient(app)
