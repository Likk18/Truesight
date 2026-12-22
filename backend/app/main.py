from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.health import router as health_router
from app.api.subjects import router as subjects_router
from app.api.cases import router as cases_router
from app.api.documents import router as documents_router
from app.api.readiness import router as readiness_router
from app.api.sessions import router as sessions_router
from app.api.face_stream import router as face_stream_router
from app.api.websocket import router as websocket_router
from app.api.reports import router as reports_router
from app.api.analytics import router as analytics_router
from app.errors import DomainError
from fastapi.responses import JSONResponse
from app.config import settings
from app.db.migrations import initialize_database


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.ensure_data_dir()
    initialize_database()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(health_router)
app.include_router(subjects_router)
app.include_router(cases_router)
app.include_router(documents_router)
app.include_router(readiness_router)
app.include_router(sessions_router)
app.include_router(face_stream_router)
app.include_router(websocket_router)
app.include_router(reports_router)
app.include_router(analytics_router)


@app.exception_handler(DomainError)
def domain_error_handler(_, exc: DomainError):
    return JSONResponse(status_code=exc.status_code, content={"code": exc.code, "message": exc.message, "details": exc.details})

backend_root = Path(__file__).resolve().parents[1]
configured_frontend_dist = Path(settings.frontend_dist)
frontend_dist = configured_frontend_dist if configured_frontend_dist.is_absolute() else (backend_root / configured_frontend_dist).resolve()
if frontend_dist.exists():
    assets_dir = frontend_dist / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")


@app.get("/", include_in_schema=False)
@app.get("/case-setup", include_in_schema=False)
@app.get("/assessment", include_in_schema=False)
@app.get("/assessment/{session_id}", include_in_schema=False)
@app.get("/evidence-reports", include_in_schema=False)
@app.get("/reports/{report_id}", include_in_schema=False)
@app.get("/system-analytics", include_in_schema=False)
def frontend_shell() -> FileResponse:
    index_path = frontend_dist / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=503, detail="Frontend has not been built yet")
    return FileResponse(index_path)
