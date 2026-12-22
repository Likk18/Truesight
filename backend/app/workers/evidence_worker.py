from __future__ import annotations

import json
from pathlib import Path
from sqlalchemy.orm import Session
from app.db.repositories import Repository
from app.domain.enums import DocumentStatus
from app.inference.evidence_adapter import EvidenceAdapter
from app.storage.artifacts import ArtifactStore
from app.config import settings
from app.workers.events import event_bus, EventEnvelope


class EvidenceWorker:
    def __init__(self, db: Session):
        self.repository = Repository(db)
        self.store = ArtifactStore(settings.data_dir)
        self.adapter = EvidenceAdapter(self.store)

    def index_case(self, case_id: str) -> dict:
        documents = list(self.repository.list_documents(case_id))
        if not documents:
            return {"case_id": case_id, "status": "NO_DOCUMENTS", "documents": []}

        self.repository.set_case_documents_status(case_id, DocumentStatus.INDEXING)

        pdf_paths = []
        for doc in documents:
            try:
                pdf_path = self.store.resolve(doc.stored_path)
                pdf_paths.append(pdf_path)
            except Exception as exc:
                doc.status = DocumentStatus.FAILED
                doc.error_message = str(exc)
        self.repository.db.commit()

        try:
            valid_paths = [p for p in pdf_paths if p.exists()]
            summary = self.adapter.index_case(case_id, valid_paths)
            self.repository.set_case_documents_status(case_id, DocumentStatus.INDEXED)
            return summary
        except Exception as exc:
            for doc in documents:
                doc.status = DocumentStatus.FAILED
                doc.error_message = str(exc)
            self.repository.db.commit()
            raise RuntimeError(f"Indexing failed for case {case_id}: {exc}") from exc

    async def evaluate_sentence(self, session_id: str, sentence_id: str, statement: str) -> dict:
        session = self.repository.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found.")

        case_id = session.case_id

        proc_event = EventEnvelope.create("evidence_processing", session_id, {"sentence_id": sentence_id, "statement": statement})
        await event_bus.publish(proc_event)

        try:
            import asyncio
            raw_result = await asyncio.to_thread(self.adapter.evaluate, case_id, statement)
            verdict = str(raw_result.get("verdict", "Insufficient Evidence")).strip()
            status_map = {
                "Supported": "SUPPORTED",
                "Consistent with Evidence": "SUPPORTED",
                "Contradicted": "CONTRADICTED",
                "High Inconsistency": "CONTRADICTED",
                "Moderate Inconsistency": "CONTRADICTED",
                "Possible Inconsistency": "MIXED",
                "Mixed": "MIXED",
                "No Clear Inconsistency": "MIXED",
                "No Evidence": "INSUFFICIENT_EVIDENCE",
                "No Statement": "INSUFFICIENT_EVIDENCE",
                "Insufficient Evidence": "INSUFFICIENT_EVIDENCE",
                "No Index": "INSUFFICIENT_EVIDENCE",
            }
            mapped_status = status_map.get(verdict, "INSUFFICIENT_EVIDENCE")

            raw_conf = float(raw_result.get("confidence", 0.0) or 0.0)
            norm_conf = raw_conf / 100.0 if raw_conf > 1.0 else max(0.0, min(1.0, raw_conf))

            if verdict in {"Supported", "Consistent with Evidence"}:
                inconsistency_idx = round(max(0.0, min(1.0, 1.0 - norm_conf)), 3)
                is_eligible = True
                sufficiency = "SUFFICIENT"
            elif verdict in {"Contradicted", "High Inconsistency", "Moderate Inconsistency"}:
                inconsistency_idx = round(max(0.0, min(1.0, norm_conf)), 3)
                is_eligible = True
                sufficiency = "SUFFICIENT"
            elif verdict in {"Mixed", "Possible Inconsistency"}:
                inconsistency_idx = 0.5
                is_eligible = True
                sufficiency = "SUFFICIENT"
            elif verdict == "No Clear Inconsistency":
                inconsistency_idx = None
                is_eligible = False
                sufficiency = "PARTIAL"
            else:
                inconsistency_idx = None
                is_eligible = False
                sufficiency = "INSUFFICIENT"

            raw_excerpts = raw_result.get("evidence", []) or []
            norm_excerpts = [
                {
                    "document_id": exc.get("document_id"),
                    "page_number": exc.get("page_number") or exc.get("page"),
                    "chunk_text": exc.get("chunk_text") or exc.get("text", ""),
                    "score": exc.get("score") if exc.get("score") is not None else exc.get("distance"),
                }
                for exc in raw_excerpts
                if isinstance(exc, dict)
            ]

            explanation_raw = raw_result.get("explanation")
            explanation_summary = (
                explanation_raw.get("summary")
                if isinstance(explanation_raw, dict)
                else (str(explanation_raw) if explanation_raw else None)
            )

            finding = {
                "statement": statement,
                "status": mapped_status,
                "mapped_class_label": verdict,
                "inconsistency_index": inconsistency_idx,
                "excerpts": norm_excerpts,
                "verifier_confidence": round(norm_conf, 3),
                "evidence_sufficiency": sufficiency,
                "eligible_for_fusion": is_eligible,
                "explanation": explanation_summary,
                "exclusion_reason": None if is_eligible else (explanation_summary or "No explicit conflict or support established in indexed documents."),
            }
        except Exception as exc:
            finding = {
                "statement": statement,
                "status": "INSUFFICIENT_EVIDENCE",
                "mapped_class_label": "Error",
                "inconsistency_index": None,
                "excerpts": [],
                "verifier_confidence": 0.0,
                "evidence_sufficiency": "INSUFFICIENT",
                "eligible_for_fusion": False,
                "exclusion_reason": str(exc),
            }

        self.repository.add_modality_observation(session_id, "evidence", json.dumps(finding))
        self.repository.update_transcript_sentence_status(sentence_id, finding["status"])

        finding_event = EventEnvelope.create("evidence_finding", session_id, {"sentence_id": sentence_id, **finding})
        await event_bus.publish(finding_event)

        from app.workers.fusion_coordinator import FusionCoordinator
        fusion_coord = FusionCoordinator(self.repository.db)
        await fusion_coord.update_and_publish(session_id, evidence_override=finding)

        return finding
