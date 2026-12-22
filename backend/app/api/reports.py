from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.db.engine import get_db
from app.db.repositories import Repository
from app.domain.reports import ReportRead
from app.services.report_service import ReportService
from app.storage.artifacts import ArtifactStore
from app.config import settings

router = APIRouter(prefix="/api", tags=["reports"])


def get_repository(db: Session = Depends(get_db)) -> Repository:
    return Repository(db)


@router.get("/reports", response_model=list[ReportRead])
def list_reports(repository: Repository = Depends(get_repository)):
    return repository.list_reports()


@router.get("/reports/{report_id}", response_model=ReportRead)
def get_report(report_id: str, repository: Repository = Depends(get_repository)):
    return repository.get_report(report_id)


@router.get("/reports/{report_id}/status")
def get_report_status(report_id: str, repository: Repository = Depends(get_repository)):
    report = repository.get_report(report_id)
    exports = [
        {
            "format": exp.format,
            "status": exp.status,
            "artifact_path": exp.artifact_path,
            "error_message": exp.error_message,
        }
        for exp in report.exports
    ]
    return {"report_id": report.id, "status": "COMPLETED", "exports": exports}


@router.get("/reports/{report_id}/export/json")
def export_report_json(report_id: str, repository: Repository = Depends(get_repository)):
    report = repository.get_report(report_id)
    store = ArtifactStore(settings.data_dir)
    json_export = next((exp for exp in report.exports if exp.format == "json"), None)
    if json_export and store.exists(json_export.artifact_path):
        file_path = store.resolve(json_export.artifact_path)
        return FileResponse(file_path, media_type="application/json", filename=f"report_{report_id}.json")
    if report.payload_json:
        return FileResponse(
            path=store.resolve(report.artifact_path) if report.artifact_path else None,
            media_type="application/json",
            filename=f"report_{report_id}.json",
        )
    raise HTTPException(status_code=404, detail="JSON export not found")


@router.get("/reports/{report_id}/export/pdf")
def export_report_pdf(report_id: str, repository: Repository = Depends(get_repository)):
    report = repository.get_report(report_id)
    store = ArtifactStore(settings.data_dir)
    pdf_export = next((exp for exp in report.exports if exp.format == "pdf" and exp.status == "COMPLETED"), None)
    if pdf_export and store.exists(pdf_export.artifact_path):
        file_path = store.resolve(pdf_export.artifact_path)
        return FileResponse(file_path, media_type="application/pdf", filename=f"report_{report_id}.pdf")
    raise HTTPException(status_code=404, detail="PDF export not found or failed")


@router.post("/reports/{report_id}/export/{export_format}/retry", response_model=ReportRead)
def retry_export(report_id: str, export_format: str, db: Session = Depends(get_db)):
    service = ReportService(db)
    try:
        return service.retry_export(report_id, export_format)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
