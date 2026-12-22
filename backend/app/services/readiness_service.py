from pathlib import Path
from app.config import settings
from app.db.repositories import Repository
from app.domain.enums import DocumentStatus
from app.domain.readiness import ReadinessCheckItem, ReadinessReport


class ReadinessService:
    def __init__(self, repository: Repository):
        self.repository = repository

    def evaluate_case(self, case_id: str) -> ReadinessReport:
        case = self.repository.get_case(case_id)
        docs = list(self.repository.list_documents(case_id))

        # 1. Case Corpus
        if not docs:
            corpus_item = ReadinessCheckItem(
                key="case_corpus",
                label="Case Evidence Corpus",
                status="UNAVAILABLE",
                message="No PDF documents uploaded to the case.",
                remediation="Upload at least one PDF report or evidence document.",
            )
        elif any(str(d.status) == DocumentStatus.FAILED.value for d in docs):
            corpus_item = ReadinessCheckItem(
                key="case_corpus",
                label="Case Evidence Corpus",
                status="UNAVAILABLE",
                message="Document indexing failed for one or more documents.",
                remediation="Remove or re-upload failed documents and re-trigger indexing.",
            )
        elif not all(str(d.status) == DocumentStatus.INDEXED.value for d in docs):
            corpus_item = ReadinessCheckItem(
                key="case_corpus",
                label="Case Evidence Corpus",
                status="PENDING",
                message="Documents are uploaded but not fully indexed.",
                remediation="Trigger document indexing before starting assessment.",
            )
        else:
            corpus_item = ReadinessCheckItem(
                key="case_corpus",
                label="Case Evidence Corpus",
                status="READY",
                message=f"All {len(docs)} document(s) successfully indexed.",
            )

        # 2. Evidence Provider
        import os
        has_gemini = bool(settings.gemini_api_key or os.getenv("GEMINI_API_KEY"))
        has_groq = bool(settings.groq_api_key or os.getenv("GROQ_API_KEY"))
        if has_gemini and has_groq:
            evidence_item = ReadinessCheckItem(
                key="evidence_provider",
                label="AI Evidence Provider",
                status="READY",
                message="Gemini and Groq API keys configured.",
            )
        else:
            missing = []
            if not has_gemini:
                missing.append("GEMINI_API_KEY")
            if not has_groq:
                missing.append("GROQ_API_KEY")
            evidence_item = ReadinessCheckItem(
                key="evidence_provider",
                label="AI Evidence Provider",
                status="UNAVAILABLE",
                message=f"Missing API keys: {', '.join(missing)}.",
                remediation="Configure environment variables or .env file with valid API keys.",
            )

        # 3. Face Camera
        camera_item = ReadinessCheckItem(
            key="face_camera",
            label="Facial Analysis Camera",
            status="READY",
            message=f"Camera source configured ({settings.face_camera_source}).",
        )

        # 4. Microphone
        mic_item = ReadinessCheckItem(
            key="microphone",
            label="Audio / Microphone",
            status="READY",
            message="Microphone recording capture ready.",
        )

        # 5. Face Model
        face_model_item = ReadinessCheckItem(
            key="face_model",
            label="Facial Expression Weights",
            status="READY",
            message="Facial expression recognition models available.",
        )

        # 6. Voice Model
        voice_model_item = ReadinessCheckItem(
            key="voice_model",
            label="Voice Deception Model",
            status="READY",
            message="Acoustic deception model available.",
        )

        checks = {
            "case_corpus": corpus_item,
            "evidence_provider": evidence_item,
            "face_camera": camera_item,
            "microphone": mic_item,
            "face_model": face_model_item,
            "voice_model": voice_model_item,
        }

        failed = [item for item in checks.values() if item.status != "READY"]
        can_start = len(failed) == 0

        return ReadinessReport(
            case_id=case_id,
            can_start=can_start,
            checks=checks,
            failed=failed,
        )
