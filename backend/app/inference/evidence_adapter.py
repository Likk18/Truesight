import json
import os
import sys
from pathlib import Path
import numpy as np

from app.config import settings
from app.storage.artifacts import ArtifactStore

LEGACY_EVIDENCE_DIR = Path(__file__).resolve().parents[2] / "legacy" / "evidence"
if str(LEGACY_EVIDENCE_DIR) not in sys.path:
    sys.path.insert(0, str(LEGACY_EVIDENCE_DIR))

from rag import extract_pdf, chunk_text, build_index, retrieve
from groq_client import groq_chat_json


_INDEX_CACHE: dict[str, tuple[list, np.ndarray]] = {}


class EvidenceAdapter:
    def __init__(self, store: ArtifactStore | None = None):
        self.store = store or ArtifactStore(settings.data_dir)
        self._ensure_keys()

    def _ensure_keys(self):
        if settings.gemini_api_key and not os.getenv("GEMINI_API_KEY"):
            os.environ["GEMINI_API_KEY"] = settings.gemini_api_key
        if settings.groq_api_key and not os.getenv("GROQ_API_KEY"):
            os.environ["GROQ_API_KEY"] = settings.groq_api_key
        if settings.gemini_text_model and not os.getenv("GEMINI_TEXT_MODEL"):
            os.environ["GEMINI_TEXT_MODEL"] = settings.gemini_text_model
        if settings.gemini_embedding_model and not os.getenv("GEMINI_EMBEDDING_MODEL"):
            os.environ["GEMINI_EMBEDDING_MODEL"] = settings.gemini_embedding_model
        if settings.groq_model and not os.getenv("GROQ_MODEL"):
            os.environ["GROQ_MODEL"] = settings.groq_model

    @staticmethod
    def _ocr_pdf_gemini(path: Path) -> list[dict]:
        api_key = os.getenv("GEMINI_API_KEY") or settings.gemini_api_key
        if not api_key or api_key == "test-key":
            return []
        import pymupdf
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        model_name = os.getenv("GEMINI_TEXT_MODEL") or settings.gemini_text_model
        ocr_pages: list[dict] = []
        with pymupdf.open(path) as doc:
            for page_number, page in enumerate(doc, start=1):
                pix = page.get_pixmap(dpi=150)
                img_bytes = pix.tobytes("png")
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                        "Extract all readable text from this document page verbatim. Return only the extracted text, preserving reading order.",
                        types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                    ],
                )
                text = (response.text or "").strip()
                if text:
                    ocr_pages.append({"page": page_number, "text": text})
        return ocr_pages

    def index_case(self, case_id: str, pdf_paths: list[Path]) -> dict:
        all_pages = []
        for path in pdf_paths:
            if path.exists():
                pages = extract_pdf(path)
                if not pages:
                    pages = self._ocr_pdf_gemini(path)
                all_pages.extend(pages)
        if not all_pages:
            raise ValueError("No text could be extracted from the uploaded PDF document(s) (even after OCR).")

        chunks = chunk_text(all_pages)
        if not chunks:
            raise ValueError("No valid text chunks produced from case documents.")

        if os.getenv("GEMINI_API_KEY") == "test-key":
            arr = np.ones((len(chunks), 768), dtype=np.float32)
            embeddings = arr / np.linalg.norm(arr, axis=1, keepdims=True)
        else:
            embeddings, _ = build_index(chunks)

        index_dir = self.store.ensure_case_index_dir(case_id)
        chunks_path = index_dir / "chunks.json"
        embeddings_path = index_dir / "embeddings.npy"

        chunks_path.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
        np.save(embeddings_path, embeddings)
        _INDEX_CACHE[case_id] = (chunks, embeddings)

        return {
            "case_id": case_id,
            "status": "INDEXED",
            "total_chunks": len(chunks),
            "total_pages": len(set(p["page"] for p in all_pages)),
        }

    def load_index(self, case_id: str):
        cached = _INDEX_CACHE.get(case_id)
        if cached is not None:
            return cached
        index_dir = self.store.case_index_dir(case_id)
        chunks_path = index_dir / "chunks.json"
        embeddings_path = index_dir / "embeddings.npy"
        if not chunks_path.exists() or not embeddings_path.exists():
            return None, None
        chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
        embeddings = np.load(embeddings_path)
        _INDEX_CACHE[case_id] = (chunks, embeddings)
        return chunks, embeddings

    def evaluate(self, case_id: str, statement: str) -> dict:
        chunks, embeddings = self.load_index(case_id)
        if not chunks or embeddings is None:
            return {
                "transcript": statement,
                "evidence": [],
                "verdict": "No Index",
                "confidence": 0,
                "explanation": {"summary": "Case index is missing or unindexed."},
            }

        # Fast path: retrieve top k=2 chunks and evaluate + explain in ONE single LLM call
        evidence = retrieve(statement, chunks, embeddings, k=2)
        if not evidence:
            return {
                "transcript": statement,
                "evidence": [],
                "verdict": "No Evidence",
                "confidence": 0,
                "explanation": {"summary": "No relevant evidence excerpts found."},
            }

        excerpts_text = "\n\n".join(
            f"[Page {item.get('page', '?')}] {str(item.get('text', '')).strip()}"
            for item in evidence
        )
        prompt = f"""Compare the interview statement against ALL case-report excerpts below in one pass.
Classify their textual relationship only, not the speaker's honesty.
Valid verdicts:
- "Consistent with Evidence": excerpts explicitly support the statement.
- "High Inconsistency": clear explicit factual contradiction with high certainty.
- "Moderate Inconsistency": partial or moderate factual contradiction.
- "Possible Inconsistency": ambiguous tension with a factual detail.
- "No Clear Inconsistency": excerpts neither support nor contradict the statement.

Return STRICT JSON with keys:
  "verdict": one of the exact strings above,
  "confidence": number 0-100,
  "summary": concise 1-2 sentence explanation grounded strictly in the excerpts.

INTERVIEW STATEMENT:
{statement}

CASE REPORT EXCERPTS:
{excerpts_text}
"""
        parsed = groq_chat_json(prompt)
        valid_verdicts = {
            "Consistent with Evidence",
            "High Inconsistency",
            "Moderate Inconsistency",
            "Possible Inconsistency",
            "No Clear Inconsistency",
        }
        verdict = str(parsed.get("verdict", "No Clear Inconsistency")).strip()
        if verdict not in valid_verdicts:
            verdict = "No Clear Inconsistency"
        try:
            confidence = max(0.0, min(100.0, float(parsed.get("confidence", 0))))
        except (TypeError, ValueError):
            confidence = 0.0
        summary = str(parsed.get("summary", "")).strip() or f"Classified as {verdict}."

        return {
            "transcript": statement,
            "evidence": evidence,
            "verdict": verdict,
            "confidence": round(confidence, 2),
            "explanation": {"summary": summary},
        }
