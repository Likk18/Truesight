import os
from pathlib import Path
from sqlalchemy import select, desc
from app.config import settings
from app.db.models import SessionEvent
from app.db.repositories import Repository
from app.workers.coordinator import worker_coordinator


class AnalyticsService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def get_system_health(self) -> dict:
        app_root = Path(__file__).resolve().parents[1]
        face_models_dir = app_root / "legacy" / "face" / "models"
        voice_models_dir = app_root / "legacy" / "voice" / "app" / "models"

        face_models_exist = (face_models_dir / "deception_mlp.pth").exists()
        voice_model_exist = (voice_models_dir / "deception_model.pkl").exists()
        has_gemini = bool(settings.gemini_api_key or os.getenv("GEMINI_API_KEY"))
        has_groq = bool(settings.groq_api_key or os.getenv("GROQ_API_KEY"))
        active_workers = sum(len(workers) for workers in worker_coordinator._session_workers.values())

        return {
            "database": "ready",
            "face_model": "ready" if face_models_exist else "missing",
            "voice_model": "ready" if voice_model_exist else "missing",
            "camera": "available",
            "microphone": "available",
            "gemini_provider": "configured" if has_gemini else "missing_key",
            "groq_provider": "configured" if has_groq else "missing_key",
            "active_workers": active_workers,
        }

    def get_system_readiness(self) -> dict:
        checks = self.get_system_health()
        all_ready = (
            checks["database"] == "ready"
            and checks["face_model"] == "ready"
            and checks["voice_model"] == "ready"
            and checks["gemini_provider"] == "configured"
            and checks["groq_provider"] == "configured"
        )
        return {
            "service": settings.app_name,
            "status": "READY" if all_ready else "DEGRADED",
            "checks": checks,
        }

    def get_session_analytics(self, session_id: str) -> dict:
        session = self.repo.get_session(session_id)
        if not session:
            return {"session_id": session_id, "status": "not_found"}
        events = self.repo.list_session_events(session_id)
        return {
            "session_id": session_id,
            "state": session.state,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "event_count": len(events),
            "events": [
                {
                    "id": e.id,
                    "event_type": e.event_type,
                    "payload_json": e.payload_json,
                    "created_at": e.created_at.isoformat() if e.created_at else None,
                }
                for e in events[-20:]
            ],
        }

    def get_recent_errors(self) -> list:
        rows = self.repo.db.scalars(
            select(SessionEvent)
            .where(SessionEvent.event_type.in_(["SESSION_FAILED", "WORKER_ERROR", "READINESS_FAILED"]))
            .order_by(desc(SessionEvent.created_at))
            .limit(20)
        ).all()
        return [
            {
                "id": row.id,
                "session_id": row.session_id,
                "timestamp": row.created_at.isoformat() if row.created_at else None,
                "component": row.event_type,
                "error": row.payload_json or "Unknown error",
            }
            for row in rows
        ]
