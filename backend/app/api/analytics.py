from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.engine import get_db
from app.db.repositories import Repository
from app.services.analytics_service import AnalyticsService

router = APIRouter(tags=["analytics"])


def service(db: Session = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(Repository(db))


@router.get("/api/system/health")
def get_system_health(svc: AnalyticsService = Depends(service)):
    return svc.get_system_health()


@router.get("/api/system/readiness")
def get_system_readiness(svc: AnalyticsService = Depends(service)):
    return svc.get_system_readiness()


@router.get("/api/analytics/sessions/{session_id}")
def get_session_analytics(session_id: str, svc: AnalyticsService = Depends(service)):
    res = svc.get_session_analytics(session_id)
    if res.get("status") == "not_found":
        raise HTTPException(status_code=404, detail="Session not found")
    return res


@router.get("/api/analytics/recent-errors")
def get_recent_errors(svc: AnalyticsService = Depends(service)):
    return svc.get_recent_errors()
