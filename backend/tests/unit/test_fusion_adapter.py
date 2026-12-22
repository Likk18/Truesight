import pytest
from app.inference.fusion_adapter import FusionAdapter

def test_fusion_snapshot_has_one_primary_index_and_explicit_unavailable_values():
    adapter = FusionAdapter()
    snapshot = adapter.normalize(session_id="s-1", face=None, voice=None, evidence=None)
    assert set(snapshot.model_dump()) >= {
        "fusion_index", "display_state", "modality_signals", "excluded_modalities",
        "exclusion_reasons", "evidence_sufficiency", "agreement", "rationale", "timestamp"
    }
    assert snapshot.fusion_index is None or 0 <= snapshot.fusion_index <= 1
    assert snapshot.display_state in {"READY", "MIXED", "CONFLICTED", "INCONCLUSIVE", "UNAVAILABLE"}
