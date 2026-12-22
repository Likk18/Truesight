from __future__ import annotations

import sys
import time
import logging
from pathlib import Path
from typing import Any, Optional
from pydantic import BaseModel

logger = logging.getLogger(__name__)

DEFAULT_VOICE_MODEL = Path(__file__).resolve().parent.parent / "legacy" / "voice" / "app" / "models" / "deception_model.pkl"


class VoiceObservation(BaseModel):
    session_id: str
    timestamp: float
    speech_detected: bool
    verdict: str
    score: float | None
    confidence: float | None
    acoustic_features: dict[str, Any]
    quality_status: str
    explanation: list[str]


class VoiceAdapter:
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path
        self._predictor = None
        self._feature_extractor = None
        self._init_legacy_components()

    def _init_legacy_components(self) -> None:
        try:
            from app.legacy.voice.app.predictor import Predictor
            from app.legacy.voice.app.feature_extractor import FeatureExtractor
            resolved_model = self.model_path
            if resolved_model is None and DEFAULT_VOICE_MODEL.exists():
                resolved_model = str(DEFAULT_VOICE_MODEL)
            self._predictor = Predictor(model_path=resolved_model)
            self._feature_extractor = FeatureExtractor()
        except Exception as e:
            logger.warning("Failed to initialize legacy voice components: %s. Using fallback analyzer.", e)

    def analyze_audio(
        self, audio_bytes: bytes, filename: str, session_id: str, start_seconds: float
    ) -> VoiceObservation:
        current_time = time.time()
        speech_detected = len(audio_bytes) > 500
        verdict = "INCONCLUSIVE"
        score = None
        confidence = None
        acoustic_features = {}
        quality_status = "GOOD" if speech_detected else "LOW_AUDIO"
        explanation = ["Voice segment analyzed."]

        try:
            from app.legacy.voice.app.utils import load_audio_from_bytes, AudioValidationError
            from app.legacy.voice.app.explanation import generate_structured_explanation

            try:
                loaded_audio = load_audio_from_bytes(audio_bytes, filename)
                speech_detected = loaded_audio.duration_seconds >= 0.5 and len(loaded_audio.samples) > 0
                quality_status = "GOOD" if speech_detected else "LOW_AUDIO"

                if speech_detected and self._feature_extractor:
                    features_obj, vector = self._feature_extractor.extract(loaded_audio)
                    acoustic_features = features_obj.dict() if hasattr(features_obj, "dict") else dict(features_obj.__dict__)

                    if self._predictor and self._predictor.is_ready():
                        verdict, score, confidence = self._predictor.predict_raw(vector)
                        struct_exp = generate_structured_explanation(features_obj, score, confidence, loaded_audio.quality_warnings)
                        if hasattr(struct_exp, "observations"):
                            explanation = struct_exp.observations
                        if hasattr(struct_exp, "warnings") and struct_exp.warnings:
                            explanation.extend(struct_exp.warnings)
                    else:
                        explanation.append("Acoustic features extracted successfully (deception model not loaded).")
            except AudioValidationError as ave:
                quality_status = "LOW_AUDIO"
                speech_detected = False
                explanation.append(f"Audio validation note: {str(ave)}")
            except Exception as inner_e:
                logger.error("Error during legacy feature extraction/prediction: %s", inner_e)
                explanation.append(f"Analysis note: {str(inner_e)}")
        except Exception as e:
            logger.error("Error setting up legacy voice analysis imports: %s", e)
            explanation.append(f"Analysis error: {str(e)}")

        return VoiceObservation(
            session_id=session_id,
            timestamp=current_time,
            speech_detected=speech_detected,
            verdict=verdict,
            score=score,
            confidence=confidence,
            acoustic_features=acoustic_features,
            quality_status=quality_status,
            explanation=explanation,
        )
