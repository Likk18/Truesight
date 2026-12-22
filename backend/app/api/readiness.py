from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.config import settings
from app.db.engine import get_db
from app.db.repositories import Repository
from app.domain.readiness import ReadinessReport
from app.services.readiness_service import ReadinessService

router = APIRouter(tags=["readiness"])


def service(db: Session = Depends(get_db)) -> ReadinessService:
    return ReadinessService(Repository(db))


@router.get("/api/cases/{case_id}/readiness", response_model=ReadinessReport)
def get_case_readiness(case_id: str, svc: ReadinessService = Depends(service)):
    return svc.evaluate_case(case_id)


@router.post("/api/cases/{case_id}/readiness", response_model=ReadinessReport)
def post_case_readiness(case_id: str, svc: ReadinessService = Depends(service)):
    return svc.evaluate_case(case_id)


@router.get("/api/system/readiness", response_model=dict)
def get_system_readiness():
    has_gemini = bool(settings.gemini_api_key)
    has_groq = bool(settings.groq_api_key)
    ready = has_gemini and has_groq
    return {
        "service": settings.app_name,
        "status": "READY" if ready else "DEGRADED",
        "gemini_configured": has_gemini,
        "groq_configured": has_groq,
    }
