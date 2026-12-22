from __future__ import annotations

import json
from sqlalchemy import select, desc, text
from sqlalchemy.orm import Session
from app.db.models import ModalityObservation
from app.db.repositories import Repository
from app.inference.fusion_adapter import FusionAdapter, FusionSnapshot
from app.workers.events import event_bus, EventEnvelope


class FusionCoordinator:
    def __init__(self, db: Session):
        self.repository = Repository(db)
        self.adapter = FusionAdapter()

    def _latest(self, session_id: str, modality: str):
        row = self.repository.db.scalar(
            select(ModalityObservation)
            .where(
                ModalityObservation.session_id == session_id,
                ModalityObservation.modality == modality,
            )
            .order_by(desc(text("rowid")))
            .limit(1)
        )
        return json.loads(row.payload_json) if row and row.payload_json else None

    async def update_and_publish(
        self,
        session_id: str,
        evidence_override: dict | None = None,
    ) -> FusionSnapshot:
        session = self.repository.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found.")

        face_obs = self._latest(session_id, "face")
        voice_obs = self._latest(session_id, "voice")
        evidence_obs = evidence_override if evidence_override is not None else self._latest(session_id, "evidence")

        snapshot = self.adapter.normalize(
            session_id=session_id,
            face=face_obs,
            voice=voice_obs,
            evidence=evidence_obs,
        )

        self.repository.add_fusion_snapshot(session_id, snapshot.model_dump_json())

        event = EventEnvelope.create("fusion_snapshot", session_id, snapshot.model_dump())
        await event_bus.publish(event)

        return snapshot
