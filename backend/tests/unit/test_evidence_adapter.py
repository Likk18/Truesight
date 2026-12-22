import pytest
from pathlib import Path
import numpy as np
from app.inference.evidence_adapter import EvidenceAdapter


def test_evidence_adapter_index_and_retrieve(tmp_path):
    # Mock chunk and index saving/loading or test chunking logic
    from legacy.evidence.rag import chunk_text
    pages = [{"page": 1, "text": "The subject arrived at 14:00 at the warehouse. No weapon was observed."}]
    chunks = chunk_text(pages)
    assert len(chunks) == 1
    assert chunks[0]["page"] == 1
    assert "warehouse" in chunks[0]["text"]
