from __future__ import annotations

import time
from typing import Any, Dict, List, Literal
from pydantic import BaseModel, Field


class ModalitySignal(BaseModel):
    signal: str | None = None
    score: float | None = None
    confidence: float | None = None
    status: str = "UNAVAILABLE"


class AgreementSummary(BaseModel):
    consensus: str = "INCONCLUSIVE"
    score: float | None = None


class FusionSnapshot(BaseModel):
    session_id: str
    timestamp: float = Field(default_factory=time.time)
    fusion_index: float | None = None
    display_state: Literal["TRUTHFUL", "DECEPTIVE", "READY", "MIXED", "CONFLICTED", "INCONCLUSIVE", "UNAVAILABLE"] = "UNAVAILABLE"
    modality_signals: dict[str, ModalitySignal] = Field(default_factory=dict)
    eligible_modalities: list[str] = Field(default_factory=list)
    excluded_modalities: list[str] = Field(default_factory=list)
    exclusion_reasons: dict[str, str] = Field(default_factory=dict)
    evidence_sufficiency: str = "INSUFFICIENT"
    agreement: AgreementSummary = Field(default_factory=AgreementSummary)
    rationale: str = "No modalities active or validated."
    source_observation_ids: list[str] = Field(default_factory=list)


class FusionAdapter:
    def normalize(
        self,
        session_id: str,
        face: dict | Any | None = None,
        voice: dict | Any | None = None,
        evidence: dict | Any | None = None,
    ) -> FusionSnapshot:
        modality_signals: Dict[str, ModalitySignal] = {}
        eligible: List[str] = []
        excluded: List[str] = []
        reasons: Dict[str, str] = {}
        scores: List[float] = []
        source_ids: List[str] = []

        # Process Face
        if face is not None:
            score = getattr(face, "score", None) if not isinstance(face, dict) else face.get("score")
            conf = getattr(face, "confidence", None) if not isinstance(face, dict) else face.get("confidence")
            status = getattr(face, "status", "READY") if not isinstance(face, dict) else face.get("status", "READY")
            signal = getattr(face, "signal", "NEUTRAL") if not isinstance(face, dict) else face.get("signal", "NEUTRAL")
            modality_signals["face"] = ModalitySignal(signal=signal, score=score, confidence=conf, status=status)
            if status == "READY" and score is not None:
                eligible.append("face")
                scores.append(score)
            else:
                excluded.append("face")
                reasons["face"] = "Face signal unvalidated or missing."
        else:
            modality_signals["face"] = ModalitySignal(status="UNAVAILABLE")
            excluded.append("face")
            reasons["face"] = "Face modality not provided."

        # Process Voice
        if voice is not None:
            score = getattr(voice, "score", None) if not isinstance(voice, dict) else voice.get("score")
            conf = getattr(voice, "confidence", None) if not isinstance(voice, dict) else voice.get("confidence")
            status = getattr(voice, "quality_status", "READY") if not isinstance(voice, dict) else voice.get("quality_status", "READY")
            signal = getattr(voice, "verdict", "NEUTRAL") if not isinstance(voice, dict) else voice.get("verdict", "NEUTRAL")
            modality_signals["voice"] = ModalitySignal(signal=signal, score=score, confidence=conf, status=status)
            if status in {"READY", "GOOD", "OPTIMAL", "ACCEPTABLE"} and score is not None:
                eligible.append("voice")
                scores.append(score)
            else:
                excluded.append("voice")
                reasons["voice"] = f"Voice quality status: {status}"
        else:
            modality_signals["voice"] = ModalitySignal(status="UNAVAILABLE")
            excluded.append("voice")
            reasons["voice"] = "Voice modality not provided."

        # Process Evidence
        if evidence is not None:
            score = getattr(evidence, "inconsistency_index", None) if not isinstance(evidence, dict) else evidence.get("inconsistency_index")
            conf = getattr(evidence, "verifier_confidence", None) if not isinstance(evidence, dict) else evidence.get("verifier_confidence")
            status = getattr(evidence, "status", "SUPPORTED") if not isinstance(evidence, dict) else evidence.get("status", "SUPPORTED")
            eligible_flag = getattr(evidence, "eligible_for_fusion", True) if not isinstance(evidence, dict) else evidence.get("eligible_for_fusion", True)

            modality_signals["evidence"] = ModalitySignal(signal=status, score=score, confidence=conf, status=status)
            if eligible_flag and score is not None:
                eligible.append("evidence")
                scores.append(score)
            else:
                excluded.append("evidence")
                reasons["evidence"] = getattr(evidence, "exclusion_reason", "Evidence not eligible for fusion.")
        else:
            modality_signals["evidence"] = ModalitySignal(status="UNAVAILABLE")
            excluded.append("evidence")
            reasons["evidence"] = "Evidence modality not provided."

        def _norm01(val: Any) -> float | None:
            if val is None:
                return None
            f = float(val)
            if f > 1.0:
                f = f / 100.0
            return round(max(0.0, min(1.0, f)), 4)

        scores = [_norm01(s) for s in scores]
        scores = [s for s in scores if s is not None]
        deceptive_avg = round(sum(scores) / len(scores), 4) if scores else None
        # Unified score represents truthfulness: 1.0 - mean(deceptive/inconsistency scores)
        fusion_index = round(max(0.0, min(1.0, 1.0 - deceptive_avg)), 4) if deceptive_avg is not None else None

        display_state = "UNAVAILABLE"
        if fusion_index is not None:
            display_state = "TRUTHFUL" if fusion_index >= 0.5 else "DECEPTIVE"
        elif eligible:
            display_state = "INCONCLUSIVE"

        return FusionSnapshot(
            session_id=session_id,
            timestamp=time.time(),
            fusion_index=fusion_index,
            display_state=display_state,
            modality_signals=modality_signals,
            eligible_modalities=eligible,
            excluded_modalities=excluded,
            exclusion_reasons=reasons,
            evidence_sufficiency="SUFFICIENT" if "evidence" in eligible else "INSUFFICIENT",
            agreement=AgreementSummary(consensus=display_state, score=fusion_index),
            rationale=f"Truthfulness score (1 - mean risk) across {len(eligible)} eligible modalities.",
            source_observation_ids=source_ids,
        )
