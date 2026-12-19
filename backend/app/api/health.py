from fastapi import APIRouter

from app.config import settings
from app.db.migrations import database_is_ready

router = APIRouter()


@router.get("/api/health")
def health() -> dict[str, object]:
    return {
        "service": settings.app_name,
        "status": "running",
        "public_port": settings.public_port,
        "public_services": ["fastapi"],
        "database": "ready" if database_is_ready() else "unavailable",
    }
