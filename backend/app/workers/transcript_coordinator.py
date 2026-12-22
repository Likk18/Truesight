from __future__ import annotations

import time
import uuid
from typing import Dict, List, Optional
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db.repositories import Repository


class TranscriptSentence(BaseModel):
    id: str
    session_id: str
    sequence: int
    text: str
    timestamp: float
    evidence_status: str = "PENDING"


class TranscriptCoordinator:
    def __init__(self):
        self._sessions: Dict[str, List[TranscriptSentence]] = {}
        self._seen: Dict[str, set] = {}
        self._counters: Dict[str, int] = {}
        self._current_text: Dict[str, str] = {}

    def current(self, session_id: str, text: str) -> dict:
        self._current_text[session_id] = text
        return {"session_id": session_id, "current": text}

    def get_current(self, session_id: str) -> str:
        return self._current_text.get(session_id, "")

    def finalize(self, session_id: str, text: str, timestamp: float, db: Session | None = None) -> TranscriptSentence:
        if session_id not in self._sessions:
            self._sessions[session_id] = []
            self._seen[session_id] = set()
            self._counters[session_id] = 0

        normalized = text.strip()
        bucket = round(timestamp, 0)
        dedup_key = (normalized, bucket)

        if dedup_key in self._seen[session_id]:
            for sentence in self._sessions[session_id]:
                if sentence.text.strip() == normalized and round(sentence.timestamp, 0) == bucket:
                    return sentence

        self._counters[session_id] += 1
        seq = self._counters[session_id]
        sentence_id = str(uuid.uuid4())

        sentence = TranscriptSentence(
            id=sentence_id,
            session_id=session_id,
            sequence=seq,
            text=text,
            timestamp=timestamp,
            evidence_status="PENDING",
        )

        self._seen[session_id].add(dedup_key)
        self._sessions[session_id].append(sentence)

        if db is not None:
            repo = Repository(db)
            repo.add_transcript_sentence(
                session_id=session_id,
                sequence=seq,
                text=text,
                timestamp=timestamp,
                evidence_status="PENDING"
            )
            repo.log_session_event(
                session_id=session_id,
                event_type="transcript_finalized",
                payload=sentence.model_dump_json()
            )

        return sentence

    def get_sentences(self, session_id: str, db: Session | None = None) -> List[TranscriptSentence]:
        if db is not None:
            repo = Repository(db)
            db_sentences = repo.list_transcript_sentences(session_id)
            if db_sentences:
                return [
                    TranscriptSentence(
                        id=s.id,
                        session_id=s.session_id,
                        sequence=s.sequence,
                        text=s.text,
                        timestamp=s.timestamp,
                        evidence_status=s.evidence_status,
                    )
                    for s in db_sentences
                ]
        return self._sessions.get(session_id, [])
