# TruSight Rebuild Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single-user TruSight webpage that coordinates face, voice, and document/evidence analysis behind one FastAPI port, with persistent cases/sessions/reports and a polished React dashboard.

**Architecture:** Create a modular FastAPI monolith in `backend/` with typed application contracts, SQLite persistence, local artifact storage, and internal worker interfaces. Build a React/TypeScript/Vite frontend in `frontend/`, compile it to `frontend/dist`, and serve the compiled assets from the same FastAPI process at `http://localhost:8000`; no modality service exposes a port. Adapt only the production runtime portions of the legacy face, voice, Gemini, Groq, and RAG implementations behind isolated adapters.

**Tech Stack:** Python 3.11, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2 with SQLite, PyMuPDF, ReportLab, OpenCV, MediaPipe, PyTorch, existing Gemini/Groq SDKs, React, TypeScript, Vite, Tailwind CSS, shadcn/ui/Radix primitives, Lucide icons, Recharts, Vitest, React Testing Library, Playwright, pytest, httpx.

---

## 0. Working rules and source boundaries

All implementation work occurs in `D:\Projects\TRUESIGHT`. Do not edit files in `D:\Projects\TS\UI\truesight-ai-system`.

The legacy project is a read-only source for runtime code and production assets:

- Face runtime source: `RealTime-Facial-Expression-Recognition/AU/facial_cues/`.
- Face production weights: `RealTime-Facial-Expression-Recognition/AU/models/deception_mlp.pth`, `enet_b0_8_best_vgaf.pt`, `expression_cnn.pth`, `macro_transformer.pth`, and `micro_lstm.pth`.
- Face runtime configuration: `RealTime-Facial-Expression-Recognition/AU/facial_cues/config/default.yaml`.
- Voice runtime source: `truesight-voice-analysis/voice_service/app/` excluding the service entrypoint, static page, upload data, and training/evaluation files.
- Voice production assets: `truesight-voice-analysis/voice_service/app/models/deception_model.pkl` and `model_metadata.json`.
- Evidence runtime source: `TruSight_Gemini_API/TruSight_Gemini_API/{explanation.py,gemini_client.py,groq_client.py,pipeline.py,predict.py,rag.py}`.
- Fusion source reference: `assessment_coordinator.py`; its output must be normalized into the new canonical contract rather than exposed directly to React.

Do not copy datasets, `.venv`, `.env`, API keys, cache directories, generated outputs, sample audio, research papers, training scripts, evaluation scripts, old service `main.py` files, or the old static dashboard.

Because `D:\Projects\TRUESIGHT` is not currently a Git repository, each commit step below is conditional: initialize Git before implementation if version history is desired; otherwise record the equivalent checkpoint in the task tracker and do not claim commits were made.

## 1. Target file map

### Backend

```text
backend/
  app/
    __init__.py
    main.py                         # FastAPI app, lifespan, static hosting
    config.py                       # environment/configuration model
    errors.py                       # stable API/application errors
    dependencies.py                 # service container dependencies
    api/
      __init__.py
      health.py                     # health, readiness, system diagnostics
      subjects.py                   # subject CRUD
      cases.py                      # case CRUD, snapshots, deletion
      documents.py                  # PDF upload, indexing, document status
      sessions.py                   # lifecycle REST commands/recovery
      reports.py                    # report list/detail/generation/exports
      websocket.py                  # WS session endpoint
    domain/
      __init__.py
      enums.py                      # SessionState, readiness/status enums
      contracts.py                  # shared typed Pydantic contracts
      subjects.py                   # subject/case domain DTOs
      readiness.py                  # readiness DTOs
      session.py                    # session/fusion/event DTOs
      reports.py                    # report/export DTOs
    db/
      __init__.py
      base.py                       # SQLAlchemy registry and declarative base
      engine.py                     # SQLite engine/session factory
      models.py                     # tables and relationships
      repositories.py                # focused persistence operations
      migrations.py                 # startup schema creation/version check
    storage/
      __init__.py
      artifacts.py                  # safe application data paths and cleanup
      uploads.py                    # PDF validation and durable writes
    services/
      __init__.py
      subject_service.py
      case_service.py
      document_service.py
      readiness_service.py
      session_service.py
      report_service.py
      analytics_service.py
    workers/
      __init__.py
      protocol.py                   # worker lifecycle/observation protocols
      coordinator.py                # start/stop/pause/resume/drain workers
      face_worker.py
      voice_worker.py
      transcript_coordinator.py
      evidence_worker.py
      fusion_coordinator.py
      events.py                     # event bus and WS fan-out
    inference/
      __init__.py
      face_adapter.py               # new worker-facing face adapter
      voice_adapter.py              # new worker-facing voice adapter
      evidence_adapter.py           # new worker-facing Gemini/Groq adapter
      fusion_adapter.py             # assessment coordinator normalization
    legacy/
      face/facial_cues/             # copied/adapted runtime package only
      face/models/                  # copied production face weights only
      face/config/default.yaml
      voice/app/                    # copied/adapted runtime modules only
      voice/app/models/              # copied voice model and metadata only
      evidence/                     # copied/adapted Gemini/Groq/RAG modules only
  tests/
    conftest.py
    unit/
    integration/
    contract/
    fixtures/
  requirements.txt
  pyproject.toml

scripts/
  copy_runtime_assets.py            # deterministic legacy allowlist copier
  check_runtime_manifest.py         # validates copied files and hashes
  run_server.py                     # starts only Uvicorn on port 8000
```

### Frontend

```text
frontend/
  package.json
  tsconfig.json
  vite.config.ts
  components.json
  index.html
  src/
    main.tsx
    App.tsx
    index.css
    lib/
      api.ts
      websocket.ts
      format.ts
      cn.ts
    types/
      api.ts
      session.ts
      reports.ts
    hooks/
      useActiveSession.ts
      useSessionSocket.ts
      useReadiness.ts
    components/
      ui/                            # shadcn/ui primitives
      app-shell.tsx
      status-badge.tsx
      readiness-check-list.tsx
      confirmation-dialog.tsx
      report-export-actions.tsx
      timeline.tsx
      charts/
        signal-chart.tsx
        chart-table.tsx
        fusion-meter.tsx
    pages/
      case-setup-page.tsx
      assessment-page.tsx
      evidence-reports-page.tsx
      report-review-page.tsx
      system-analytics-page.tsx
    features/
      subjects/subject-form.tsx
      cases/case-picker.tsx
      documents/pdf-uploader.tsx
      session/session-controls.tsx
      session/current-transcript.tsx
      session/facial-analysis-card.tsx
      session/voice-analysis-card.tsx
      session/voice-signals-card.tsx
      session/evidence-analysis-card.tsx
      session/fusion-hero.tsx
      reports/report-generation-page.tsx
      reports/report-review.tsx
      analytics/health-grid.tsx
  tests/
    setup.ts
    unit/
    integration/
    e2e/
```

### Project-level files

```text
.env.example
.gitignore
README.md
Makefile                     # or equivalent Windows-friendly task commands
package.json                 # root scripts may delegate to frontend
```

---

## Task 1: Establish the project foundation and one-port shell

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/requirements.txt`
- Create: `backend/app/config.py`
- Create: `backend/app/main.py`
- Create: `backend/app/db/base.py`
- Create: `backend/app/db/engine.py`
- Create: `backend/app/db/migrations.py`
- Create: `backend/app/api/health.py`
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/index.css`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `scripts/run_server.py`
- Test: `backend/tests/integration/test_health.py`

- [ ] **Step 1: Write the failing backend health test.**

```python
# backend/tests/integration/test_health.py
from fastapi.testclient import TestClient
from app.main import app


def test_health_reports_single_application_and_port_contract():
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "TruSight"
    assert payload["status"] == "running"
    assert payload["public_port"] == 8000
    assert payload["public_services"] == ["fastapi"]
```

- [ ] **Step 2: Run the test and verify it fails because the application does not exist.**

Run from `D:\Projects\TRUESIGHT`:

```bash
python -m pytest backend/tests/integration/test_health.py -q
```

Expected: collection/import failure because `app.main` is not defined.

- [ ] **Step 3: Add the minimum Python project and application shell.**

Use Python 3.11 and keep runtime dependency versions in `backend/requirements.txt`. Include FastAPI, Uvicorn, Pydantic, SQLAlchemy, aiosqlite, python-multipart, httpx, pytest, pytest-asyncio, PyMuPDF, ReportLab, OpenCV, MediaPipe, NumPy, SciPy, PyTorch, torchvision, timm, scikit-learn, pandas, python-dotenv, google-genai, groq, and the voice runtime dependencies discovered from the legacy imports. Do not copy the legacy voice virtual environment.

`backend/app/config.py` must expose a Pydantic settings object with:

```python
class Settings(BaseSettings):
    app_name: str = "TruSight"
    public_port: int = 8000
    data_dir: Path = Path("./data")
    database_url: str = "sqlite:///./data/truesight.db"
    face_camera_source: int | str = 0
    voice_window_seconds: int = 15
    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    frontend_dist: Path = Path("../frontend/dist")
```

`backend/app/main.py` must create a lifespan context that creates `data/`, initializes SQLite, and does not start a camera, microphone, provider call, or worker at application startup. Mount `/assets` and serve `frontend/dist/index.html` for `/`, `/case-setup`, `/assessment`, `/evidence-reports`, `/reports/{report_id}`, and `/system-analytics` after the frontend exists.

`backend/app/api/health.py` must return:

```json
{
  "service": "TruSight",
  "status": "running",
  "public_port": 8000,
  "public_services": ["fastapi"],
  "database": "ready"
}
```

`scripts/run_server.py` must execute only:

```python
uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
```

- [ ] **Step 4: Add the frontend shell and build-to-static workflow.**

Initialize Vite React TypeScript, Tailwind, shadcn configuration, and Lucide icons. `frontend/src/App.tsx` must render a minimal shell with links to `/case-setup`, `/assessment`, `/evidence-reports`, and `/system-analytics`. `frontend/src/index.css` must define Sandstone & Ink semantic variables, including `--background`, `--card`, `--foreground`, `--primary`, `--voice`, `--evidence`, `--success`, `--warning`, and `--conflict`.

Do not add a production Vite server. `npm run build` must output `frontend/dist`, and FastAPI must serve that output on port 8000. A Vite development server may be used only as an optional developer convenience and is not part of the application startup or acceptance path.

- [ ] **Step 5: Run backend and frontend foundation checks.**

```bash
cd backend && python -m pytest tests/integration/test_health.py -q
cd ..\frontend && npm install && npm run build
cd ..\backend && python scripts/run_server.py
```

Expected: pytest passes, Vite build creates `frontend/dist`, and `curl http://127.0.0.1:8000/api/health` returns HTTP 200. Stop the server after verification.

- [ ] **Step 6: Checkpoint.**

If Git is initialized, commit with:

```bash
git add backend frontend scripts .env.example .gitignore
 git commit -m "feat: establish one-port TruSight application shell\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>"
```

Otherwise record the passing test and build output as the foundation checkpoint.

## Task 2: Add typed domain contracts and persistent subject/case storage

**Files:**
- Create: `backend/app/domain/enums.py`
- Create: `backend/app/domain/contracts.py`
- Create: `backend/app/db/models.py`
- Create: `backend/app/db/repositories.py`
- Create: `backend/app/domain/subjects.py`
- Create: `backend/app/services/subject_service.py`
- Create: `backend/app/services/case_service.py`
- Create: `backend/app/api/subjects.py`
- Create: `backend/app/api/cases.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/unit/test_case_service.py`
- Create: `backend/tests/integration/test_subject_case_api.py`

- [ ] **Step 1: Write tests for reusable subjects and immutable case snapshots.**

```python
# backend/tests/unit/test_case_service.py
from app.services.case_service import CaseService


def test_case_copies_subject_details_at_creation(repository):
    subject = repository.create_subject(name="Asha Rao", age=34, reference_label="SR-01", context="Witness")
    case = CaseService(repository).create_case(subject.id, "Interview 01")
    repository.update_subject(subject.id, name="Changed Name", age=35)

    snapshot = repository.get_case_snapshot(case.id)
    assert snapshot.name == "Asha Rao"
    assert snapshot.age == 34
    assert snapshot.reference_label == "SR-01"
    assert snapshot.context == "Witness"
```

Add API tests for subject create/list/update, case create/list/detail, and a 404 for an unknown subject or case.

- [ ] **Step 2: Run the focused tests and verify failure.**

```bash
cd backend && python -m pytest tests/unit/test_case_service.py tests/integration/test_subject_case_api.py -q
```

Expected: failures for missing models, repository, services, and routes.

- [ ] **Step 3: Implement the database models and domain contracts.**

Define SQLAlchemy tables for `subjects`, `cases`, and `case_subject_snapshots`. Use UUID strings as primary keys, UTC-aware ISO timestamps, foreign keys, and a unique case snapshot per case. Define Pydantic response models with stable IDs and explicit current state. `CaseRead` must include the snapshot and document summary, even before document tables exist.

Define enums:

```python
class CaseStatus(str, Enum):
    PREPARING = "PREPARING"
    READY = "READY"
    ARCHIVED = "ARCHIVED"

class SessionState(str, Enum):
    PREPARING = "PREPARING"
    READY = "READY"
    STARTING = "STARTING"
    LIVE = "LIVE"
    PAUSED = "PAUSED"
    DISCONNECTED = "DISCONNECTED"
    FINALIZING = "FINALIZING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
```

- [ ] **Step 4: Implement subject and case services with snapshot semantics.**

`create_case(subject_id, title)` must read the current subject in the same database transaction, create the case, and insert an immutable snapshot. `update_subject` must never update an existing snapshot. `delete_subject` must reject deletion when cases still reference the subject and return a typed conflict; case deletion is added in Task 3 after dependent tables exist.

- [ ] **Step 5: Implement and register REST routes.**

Use these paths:

```text
GET    /api/subjects
POST   /api/subjects
PATCH  /api/subjects/{subject_id}
GET    /api/cases
POST   /api/cases
GET    /api/cases/{case_id}
GET    /api/cases/{case_id}/subject-snapshot
```

All mutations return the current resource. Validation errors use FastAPI's standard 422 shape; domain errors use `{ "code": str, "message": str, "details": object }`.

- [ ] **Step 6: Run the API tests and verify persistence.**

```bash
cd backend && python -m pytest tests/unit/test_case_service.py tests/integration/test_subject_case_api.py -q
```

Expected: all tests pass, including subject edits not changing existing case snapshots.

- [ ] **Step 7: Checkpoint.**

Commit or record the subject/case slice with the same attribution convention as Task 1.

## Task 3: Add safe multi-PDF storage, indexing, and deletion foundations

**Files:**
- Create: `backend/app/storage/artifacts.py`
- Create: `backend/app/storage/uploads.py`
- Create: `backend/app/services/document_service.py`
- Create: `backend/app/api/documents.py`
- Create: `backend/app/workers/events.py`
- Modify: `backend/app/db/models.py`
- Modify: `backend/app/db/repositories.py`
- Modify: `backend/app/services/case_service.py`
- Modify: `backend/app/domain/contracts.py`
- Create: `backend/tests/unit/test_document_service.py`
- Create: `backend/tests/integration/test_document_api.py`
- Create: `backend/tests/integration/test_case_cascade_delete.py`

- [ ] **Step 1: Write tests for PDF validation, safe paths, multiple uploads, and cascade deletion.**

Test that:

```python
def test_upload_rejects_non_pdf_and_path_traversal(client, case_id):
    response = client.post(
        f"/api/cases/{case_id}/documents",
        files={"files": ("../../escape.txt", b"not pdf", "text/plain")},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_DOCUMENT"
```

Also test two valid PDFs create two document records under the case artifact directory, duplicate filenames receive unique stored names, and deleting a case removes documents, sessions, events, and report artifacts created by fixtures.

- [ ] **Step 2: Run tests and verify failure.**

```bash
cd backend && python -m pytest tests/unit/test_document_service.py tests/integration/test_document_api.py tests/integration/test_case_cascade_delete.py -q
```

Expected: failures because document tables, storage, and routes are absent.

- [ ] **Step 3: Add document and index metadata tables.**

Create `documents` with case foreign key, original filename, stored relative path, MIME type, byte size, SHA-256, status (`UPLOADED`, `INDEXING`, `INDEXED`, `FAILED`), page count, chunk count, error message, and timestamps. Create `document_chunks` with document ID, page number, chunk text, and embedding/vector reference. Keep embeddings serialized locally as a NumPy `.npy` artifact or JSON metadata keyed by corpus; do not add a remote vector database.

Add dependent tables now so case deletion can be implemented transactionally: `sessions`, `session_events`, `transcript_sentences`, `modality_observations`, `fusion_snapshots`, `reports`, and `report_exports`, with foreign keys and cascade behavior. The session/report columns can initially contain nullable payload JSON fields and are completed in later tasks.

- [ ] **Step 4: Implement safe artifact storage.**

`ArtifactStore` must resolve all writes below `settings.data_dir`, reject paths whose resolved parent is outside that directory, generate server-side UUID filenames, and provide `delete_case_tree(case_id)`. Store files as:

```text
data/
  uploads/{case_id}/{document_id}.pdf
  indexes/{case_id}/chunks.json
  indexes/{case_id}/embeddings.npy
  reports/{report_id}.pdf
  reports/{report_id}.json
```

- [ ] **Step 5: Implement multi-file upload and indexing status routes.**

Use:

```text
POST /api/cases/{case_id}/documents       # multipart files[]
GET  /api/cases/{case_id}/documents
POST /api/cases/{case_id}/index
GET  /api/cases/{case_id}/index
DELETE /api/documents/{document_id}
DELETE /api/cases/{case_id}
```

Validate `application/pdf` and the `%PDF` file signature, enforce a configured per-file size limit, write atomically, and commit metadata only after the file write succeeds. The index route may enqueue the real index worker in Task 4; until then, return `INDEXING` and expose the status contract.

- [ ] **Step 6: Implement transactional case cascade deletion.**

The case service must collect dependent artifact paths, delete database rows in one transaction, then remove the collected files. If filesystem cleanup fails, retain a structured cleanup error and return it in diagnostics rather than claiming clean deletion. Do not delete a subject automatically when its case is deleted.

- [ ] **Step 7: Run tests and checkpoint.**

```bash
cd backend && python -m pytest tests/unit/test_document_service.py tests/integration/test_document_api.py tests/integration/test_case_cascade_delete.py -q
```

Expected: all tests pass, including no artifact outside `data/` and no surviving dependent rows after confirmed cascade deletion.

## Task 4: Implement evidence indexing and readiness gating

**Files:**
- Create: `backend/app/domain/readiness.py`
- Create: `backend/app/services/readiness_service.py`
- Create: `backend/app/workers/evidence_worker.py`
- Create: `backend/app/inference/evidence_adapter.py`
- Modify: `backend/app/services/document_service.py`
- Modify: `backend/app/api/documents.py`
- Modify: `backend/app/api/health.py`
- Create: `backend/tests/unit/test_readiness_service.py`
- Create: `backend/tests/unit/test_evidence_adapter.py`
- Create: `backend/tests/integration/test_readiness_api.py`

- [ ] **Step 1: Write readiness tests before implementation.**

Cover these cases:

```python
def test_start_readiness_requires_indexed_case_and_all_modalities():
    result = readiness_service.check(case_id, face=ready, voice=ready, evidence=provider_ready)
    assert result.can_start is False
    assert result.failed[0].key == "case_corpus"


def test_readiness_reports_permission_denial_without_leaking_provider_details():
    result = readiness_service.check(..., microphone=denied("Permission denied by browser"))
    assert result.can_start is False
    assert result.checks["microphone"].status == "DENIED"
    assert "api_key" not in result.model_dump_json()
```

Add adapter tests with mocked Gemini/Groq clients to verify PDF pages are extracted, chunks preserve 1-indexed page numbers, retrieval returns ranked excerpts, and provider failure becomes a structured `PROVIDER_UNAVAILABLE` result.

- [ ] **Step 2: Run tests and verify failure.**

```bash
cd backend && python -m pytest tests/unit/test_readiness_service.py tests/unit/test_evidence_adapter.py tests/integration/test_readiness_api.py -q
```

Expected: failures for missing readiness contracts, adapter, and routes.

- [ ] **Step 3: Copy the evidence runtime through a deterministic manifest.**

Create `scripts/copy_runtime_assets.py` with an explicit source-to-destination allowlist for `rag.py`, `predict.py`, `explanation.py`, `pipeline.py`, `gemini_client.py`, and `groq_client.py`. Exclude `.env` and replace environment loading with the new settings object. Add `scripts/check_runtime_manifest.py` to verify expected files and SHA-256 hashes recorded in `backend/legacy/manifest.json`; the checker must fail if a runtime file is missing or an excluded file appears.

- [ ] **Step 4: Implement the evidence adapter and corpus indexer.**

`EvidenceAdapter.index_case(case_id, pdf_paths)` must use the copied `extract_pdf`, `chunk_text`, and `build_index` behavior, persist chunks/pages and the embedding matrix under `data/indexes/{case_id}`, and return `IndexSummary`. `EvidenceAdapter.evaluate_statement(case_id, statement)` must retrieve excerpts and call the retained Gemini/Groq classification/explanation pipeline. Normalize every result into:

```python
class EvidenceFinding(BaseModel):
    statement: str | None
    status: Literal["SUPPORTED", "CONTRADICTED", "MIXED", "INSUFFICIENT_EVIDENCE", "NO_STATEMENT"]
    mapped_class_label: str
    inconsistency_index: float | None
    excerpts: list[EvidenceExcerpt]
    verifier_confidence: float | None
    evidence_sufficiency: str
    eligible_for_fusion: bool
    exclusion_reason: str | None
```

Provider exceptions are caught at the adapter boundary, logged server-side, and returned as unavailable evidence without exposing secrets.

- [ ] **Step 5: Implement readiness checks and routes.**

Checks must include `face_camera`, `microphone`, `face_model`, `voice_model`, `evidence_provider`, and `case_corpus`. Use:

```text
POST /api/cases/{case_id}/readiness
GET  /api/cases/{case_id}/readiness
GET  /api/system/health
GET  /api/system/readiness
```

The readiness result contains each check's key, label, status (`READY`, `UNAVAILABLE`, `DENIED`, `FAILED`, `PENDING`), message, and remediation. `can_start` is true only when all six required checks are `READY`.

- [ ] **Step 6: Connect index route to the evidence worker.**

The index operation must update document statuses, persist the case corpus summary, emit progress events when a session exists, and mark the case `READY_FOR_READINESS` only after every uploaded PDF succeeds. A failed PDF retains its error and prevents session start until it is removed or reindexed successfully.

- [ ] **Step 7: Run tests and checkpoint.**

```bash
cd backend && python -m pytest tests/unit/test_readiness_service.py tests/unit/test_evidence_adapter.py tests/integration/test_readiness_api.py -q
python scripts/check_runtime_manifest.py
```

Expected: readiness blocks missing/denied dependencies, mocked evidence tests pass, and the runtime manifest check reports all allowlisted files present.

## Task 5: Define worker protocols and implement the session state machine

**Files:**
- Create: `backend/app/workers/protocol.py`
- Create: `backend/app/workers/coordinator.py`
- Create: `backend/app/services/session_service.py`
- Create: `backend/app/api/sessions.py`
- Modify: `backend/app/domain/contracts.py`
- Modify: `backend/app/db/models.py`
- Modify: `backend/app/db/repositories.py`
- Create: `backend/tests/unit/test_session_state_machine.py`
- Create: `backend/tests/unit/test_worker_coordinator.py`
- Create: `backend/tests/integration/test_session_lifecycle_api.py`

- [ ] **Step 1: Write transition and rollback tests.**

```python
def test_pause_preserves_last_snapshot_and_stops_all_workers(fake_workers, session):
    manager.start(session.id)
    manager.pause(session.id, reason="user")
    assert repository.get_session(session.id).state == SessionState.PAUSED
    assert repository.get_latest_fusion(session.id) == last_snapshot
    assert all(worker.stop_calls == 1 for worker in fake_workers)


def test_start_rolls_back_workers_when_voice_start_fails(fake_workers, session):
    fake_workers.voice.start_error = RuntimeError("microphone unavailable")
    with pytest.raises(SessionCommandError):
        manager.start(session.id)
    assert repository.get_session(session.id).state == SessionState.FAILED
    assert fake_workers.face.stop_calls == 1
```

Test every valid transition, invalid transition, idempotent end, disconnect to paused/disconnected, and recovery returning the active session snapshot without resuming it.

- [ ] **Step 2: Run state tests and verify failure.**

```bash
cd backend && python -m pytest tests/unit/test_session_state_machine.py tests/unit/test_worker_coordinator.py tests/integration/test_session_lifecycle_api.py -q
```

Expected: failures because worker protocols and session service do not exist.

- [ ] **Step 3: Define the worker protocol and canonical session contracts.**

Use a protocol with these methods:

```python
class SessionWorker(Protocol):
    name: str
    async def start(self, context: WorkerContext) -> WorkerStartResult: ...
    async def pause(self) -> None: ...
    async def resume(self) -> WorkerStartResult: ...
    async def stop(self) -> None: ...
    async def drain(self, timeout_seconds: float) -> None: ...
    def health(self) -> WorkerHealth: ...
```

`WorkerContext` contains `session_id`, `case_id`, the case corpus ID, event publisher, artifact store, and settings. Worker start order is face, voice, transcript, evidence, fusion; all successful starts must be acknowledged before state becomes `LIVE`.

- [ ] **Step 4: Implement the state machine and persistence.**

`SessionService` must enforce:

```text
PREPARING -> READY -> STARTING -> LIVE -> PAUSED -> LIVE
LIVE -> DISCONNECTED -> PAUSED
LIVE/PAUSED -> FINALIZING -> COMPLETED
STARTING/LIVE/PAUSED/FINALIZING -> FAILED
```

Create a session with the case snapshot ID, readiness result ID, and initial state. Persist every command as a `session_events` row. Repeated `end` on `FINALIZING` or `COMPLETED` returns the existing report ID and does not create another report.

- [ ] **Step 5: Add REST lifecycle and recovery routes.**

```text
POST /api/cases/{case_id}/sessions
POST /api/sessions/{session_id}/start
POST /api/sessions/{session_id}/pause
POST /api/sessions/{session_id}/resume
POST /api/sessions/{session_id}/end
GET  /api/sessions/{session_id}
GET  /api/sessions/active
```

`POST /start` must call readiness service again server-side; the client cannot bypass the gate. `POST /resume` must require a fresh readiness pass for camera/microphone/provider checks. `GET /active` returns the persisted active session and latest dashboard snapshot after refresh.

- [ ] **Step 6: Implement disconnect behavior at the coordinator boundary.**

Expose `SessionService.handle_disconnect(session_id)` to pause workers, persist `DISCONNECTED`, preserve the latest state, and require explicit resume after reconnect. Do not resume from a WebSocket connect callback.

- [ ] **Step 7: Run tests and checkpoint.**

```bash
cd backend && python -m pytest tests/unit/test_session_state_machine.py tests/unit/test_worker_coordinator.py tests/integration/test_session_lifecycle_api.py -q
```

Expected: all lifecycle tests pass with worker startup rollback and persisted snapshots.

## Task 6: Migrate the production face runtime behind the internal face worker

**Files:**
- Create: `backend/app/inference/face_adapter.py`
- Create: `backend/app/workers/face_worker.py`
- Create: `backend/app/api/face_stream.py`
- Create: `backend/tests/unit/test_face_adapter.py`
- Create: `backend/tests/integration/test_face_worker.py`
- Create: `backend/tests/integration/test_face_stream.py`
- Create via script: `backend/app/legacy/face/facial_cues/**`
- Create via script: `backend/app/legacy/face/models/*`
- Create via script: `backend/app/legacy/face/config/default.yaml`

- [ ] **Step 1: Write adapter tests with mocked camera and pipeline.**

Test that the worker does not open the camera on import or application startup, opens it only in `start`, publishes a JPEG and observation, releases the capture in `pause`/`stop`, and returns a structured unavailable result when `VideoSource.open()` fails. Test that the stream endpoint returns 409/404 when no live session owns a frame and returns multipart JPEG frames when a session is live.

- [ ] **Step 2: Run tests and verify failure.**

```bash
cd backend && python -m pytest tests/unit/test_face_adapter.py tests/integration/test_face_worker.py tests/integration/test_face_stream.py -q
```

Expected: failures because the adapter, worker, and stream do not exist.

- [ ] **Step 3: Copy and manifest the face runtime.**

The copier must include these runtime package directories from the legacy source: `au_detection`, `capture`, `config`, `detection`, `gaze`, `head_pose`, `landmarks`, `ml_models`, `pipeline`, `temporal_spotting`, `tracking`, and `visualization`, plus package `__init__.py` files. Do not copy `api/server.py`, `training/`, `tests/`, `data/`, `output/`, or the old `main.py`.

Copy exactly these production weights and configuration:

```text
models/deception_mlp.pth
models/enet_b0_8_best_vgaf.pt
models/expression_cnn.pth
models/macro_transformer.pth
models/micro_lstm.pth
facial_cues/config/default.yaml
```

Update copied runtime code so all model/config paths resolve from `backend/app/legacy/face`, not the process working directory. Keep `cv2.VideoCapture` as the capture mechanism and preserve the existing dual-rate inference behavior where it is compatible with the worker protocol.

- [ ] **Step 4: Implement `FaceAdapter`.**

`FaceAdapter.start(session_id)` loads configuration and constructs `PipelineOrchestrator` without starting capture before the explicit call. `FaceAdapter.read_frame()` returns:

```python
class FaceFrame(BaseModel):
    session_id: str
    timestamp: float
    jpeg_bytes: bytes
    observation: FacialObservationContract
```

`pause()` sets the pipeline running flag false and releases OpenCV; `resume()` creates a fresh capture; `stop()` is idempotent. Model exceptions become `WorkerHealth(status="FAILED", message=...)` and never crash FastAPI.

- [ ] **Step 5: Implement the worker and session-scoped frame stream.**

`FaceWorker` starts a daemon thread only after `SessionService` enters `STARTING`, publishes observations through the event bus, and stores the latest JPEG in memory keyed by session ID. `GET /api/sessions/{session_id}/face/video-feed` must reject frames from any other session and terminate when the request disconnects.

- [ ] **Step 6: Run face tests and a non-camera import check.**

```bash
cd backend && python -m pytest tests/unit/test_face_adapter.py tests/integration/test_face_worker.py tests/integration/test_face_stream.py -q
python -c "from app.main import app; print('import ok')"
```

Expected: tests pass without opening a camera during import. If no physical camera is available, the adapter test suite must use fakes and the readiness check must report `UNAVAILABLE` rather than hang.

## Task 7: Migrate voice analysis and transcript production

**Files:**
- Create: `backend/app/inference/voice_adapter.py`
- Create: `backend/app/workers/voice_worker.py`
- Create: `backend/app/workers/transcript_coordinator.py`
- Create: `backend/tests/unit/test_voice_adapter.py`
- Create: `backend/tests/unit/test_transcript_coordinator.py`
- Create: `backend/tests/integration/test_voice_worker.py`
- Create via script: `backend/app/legacy/voice/app/**`
- Create via script: `backend/app/legacy/voice/app/models/deception_model.pkl`
- Create via script: `backend/app/legacy/voice/app/models/model_metadata.json`

- [ ] **Step 1: Write tests for browser audio, voice windows, and finalized sentences.**

Test that an audio blob is decoded and analyzed with the copied `FeatureExtractor`/`Predictor`, silence yields an inconclusive result without a deception score, a valid segment yields a `VoiceObservation`, and a finalized transcript sentence stores an epoch timestamp, stable sequence number, and evidence-processing state.

```python
def test_finalized_sentence_is_chronological_and_idempotent(coordinator):
    first = coordinator.finalize("s-1", "First sentence", timestamp=10.0)
    duplicate = coordinator.finalize("s-1", "First sentence", timestamp=10.0)
    assert first.sequence == 1
    assert duplicate.id == first.id
```

- [ ] **Step 2: Run tests and verify failure.**

```bash
cd backend && python -m pytest tests/unit/test_voice_adapter.py tests/unit/test_transcript_coordinator.py tests/integration/test_voice_worker.py -q
```

Expected: failures because voice adapter, transcript coordinator, and copied runtime are absent.

- [ ] **Step 3: Copy the voice runtime allowlist.**

Copy these runtime modules from `voice_service/app`: `__init__.py`, `deep_feature_extractor.py`, `explanation.py`, `feature_extractor.py`, `live_analyzer.py`, `live_audio.py`, `live_manager.py`, `model.py`, `model_loader.py`, `predictor.py`, and `utils.py`. Copy only `app/models/deception_model.pkl` and `app/models/model_metadata.json`. Do not copy `main.py`, `static/`, `uploads/`, sample audio, `.venv`, training, evaluation, research, or generated result directories.

Patch module imports to resolve inside the new package and route model paths through settings. Keep browser-driven audio as the only capture path: the browser will use `MediaRecorder`, and FastAPI receives each segment. Do not use server-side `sounddevice` to capture the user's microphone.

- [ ] **Step 4: Implement the voice adapter and worker.**

`VoiceAdapter.analyze_audio(blob, filename, session_id, start_seconds)` calls the legacy pipeline and normalizes to:

```python
class VoiceObservation(BaseModel):
    session_id: str
    timestamp: float
    speech_detected: bool
    verdict: str
    score: float | None
    confidence: float | None
    acoustic_features: dict[str, Any]
    quality_status: str
    explanation: list[str]
```

`VoiceWorker.submit_audio` rejects audio for non-LIVE sessions, serializes CPU-heavy analysis on a worker executor, persists the observation, and publishes `voice_observation` and `voice_signal_window` events. The worker must stop accepting new audio on pause/disconnect/end.

- [ ] **Step 5: Implement transcript coordination.**

The frontend submits browser transcript segments from the retained transcription integration through a typed endpoint/event. `TranscriptCoordinator.current()` publishes `transcript_current`; `finalize()` writes `transcript_sentences` and publishes `transcript_finalized`. Finalization uses a unique `(session_id, normalized_text, timestamp_bucket)` key to prevent duplicate submissions while preserving distinct repeated sentences at different times.

- [ ] **Step 6: Add audio and transcript routes.**

```text
POST /api/sessions/{session_id}/voice/audio
POST /api/sessions/{session_id}/transcript/current
POST /api/sessions/{session_id}/transcript/finalize
GET  /api/sessions/{session_id}/transcript
```

Require `Content-Type` and size limits, return 409 for paused/non-live sessions, and return safe validation errors for malformed audio.

- [ ] **Step 7: Run tests and checkpoint.**

```bash
cd backend && python -m pytest tests/unit/test_voice_adapter.py tests/unit/test_transcript_coordinator.py tests/integration/test_voice_worker.py -q
```

Expected: all tests pass; no test or runtime path opens the server microphone.

## Task 8: Add evidence sentence processing, fusion normalization, and WebSocket events

**Files:**
- Create: `backend/app/workers/fusion_coordinator.py`
- Modify: `backend/app/workers/evidence_worker.py`
- Modify: `backend/app/workers/events.py`
- Create: `backend/app/inference/fusion_adapter.py`
- Create: `backend/app/api/websocket.py`
- Modify: `backend/app/api/sessions.py`
- Create: `backend/tests/unit/test_fusion_adapter.py`
- Create: `backend/tests/unit/test_event_bus.py`
- Create: `backend/tests/contract/test_websocket_events.py`
- Create: `backend/tests/integration/test_sentence_evidence_flow.py`

- [ ] **Step 1: Write contract tests for the canonical Fusion Snapshot and event envelope.**

```python
def test_fusion_snapshot_has_one_primary_index_and_explicit_unavailable_values():
    snapshot = normalize_assessment(face=None, voice=voice, evidence=evidence)
    assert set(snapshot.model_dump()) >= {
        "fusion_index", "display_state", "modality_signals", "excluded_modalities",
        "exclusion_reasons", "evidence_sufficiency", "agreement", "rationale", "timestamp"
    }
    assert snapshot.fusion_index is None or 0 <= snapshot.fusion_index <= 1
```

```python
def test_event_envelope_has_version_session_and_server_timestamp():
    event = EventEnvelope(type="fusion_snapshot", session_id="s-1", payload={})
    assert event.version == 1
    assert event.session_id == "s-1"
    assert event.server_timestamp > 0
```

- [ ] **Step 2: Run tests and verify failure.**

```bash
cd backend && python -m pytest tests/unit/test_fusion_adapter.py tests/unit/test_event_bus.py tests/contract/test_websocket_events.py tests/integration/test_sentence_evidence_flow.py -q
```

Expected: failures for missing event bus, fusion adapter, and evidence sentence flow.

- [ ] **Step 3: Normalize the legacy assessment coordinator.**

Wrap `evaluate_assessment` from the legacy source behind `FusionAdapter`. Map documentary, facial, and vocal observations into the new contract and expose only one primary `fusion_index` field. Preserve `None` when the legacy coordinator marks the score unvalidated; display state must be `UNAVAILABLE`, `INCONCLUSIVE`, or a cautious signal state rather than inventing a calibrated probability. Keep per-stream values and exclusion reasons for diagnostics.

Use these frontend-facing fields:

```python
class FusionSnapshot(BaseModel):
    session_id: str
    timestamp: float
    fusion_index: float | None
    display_state: Literal["READY", "MIXED", "CONFLICTED", "INCONCLUSIVE", "UNAVAILABLE"]
    modality_signals: dict[str, ModalitySignal]
    eligible_modalities: list[str]
    excluded_modalities: list[str]
    exclusion_reasons: dict[str, str]
    evidence_sufficiency: str
    agreement: AgreementSummary
    rationale: str
    source_observation_ids: list[str]
```

- [ ] **Step 4: Implement the event bus and typed WebSocket endpoint.**

The event bus keeps one bounded queue per WebSocket connection and publishes an initial `session_state` plus the latest face, voice, transcript, evidence, fusion, and timeline snapshot. On queue overflow, drop high-frequency frame events before dropping durable state events. Use `WS /ws/sessions/{session_id}` and call `handle_disconnect` exactly once per session when the last browser connection is lost.

- [ ] **Step 5: Connect finalized transcript sentences to evidence processing.**

When `TranscriptCoordinator.finalize()` succeeds, enqueue the sentence for the Evidence worker. Publish `evidence_processing`, then persist and publish `evidence_finding`. If the provider fails, persist a finding with `status="INSUFFICIENT_EVIDENCE"`, `eligible_for_fusion=False`, and an explicit error-safe exclusion reason; never delete the transcript sentence.

- [ ] **Step 6: Implement fusion updates and timeline events.**

Every new face/voice/evidence observation triggers the Fusion coordinator, which writes a `fusion_snapshots` row and publishes one `fusion_snapshot` event. Publish human-readable timeline events for session state, transcript finalization, evidence finding, worker failure, pause, resume, and end. Keep last known values in the server snapshot while paused.

- [ ] **Step 7: Run contract and integration tests.**

```bash
cd backend && python -m pytest tests/unit/test_fusion_adapter.py tests/unit/test_event_bus.py tests/contract/test_websocket_events.py tests/integration/test_sentence_evidence_flow.py -q
```

Expected: all tests pass, including reconnect snapshot replacement and evidence failure preservation.

## Task 9: Implement report finalization and PDF/JSON exports

**Files:**
- Create: `backend/app/services/report_service.py`
- Create: `backend/app/api/reports.py`
- Create: `backend/app/domain/reports.py`
- Create: `backend/tests/unit/test_report_service.py`
- Create: `backend/tests/integration/test_report_api.py`
- Create: `backend/tests/integration/test_report_exports.py`
- Modify: `backend/app/services/session_service.py`
- Modify: `backend/app/workers/coordinator.py`

- [ ] **Step 1: Write report completeness and idempotency tests.**

```python
def test_report_contains_all_finalized_sentences_in_time_order(session_fixture):
    report = report_service.finalize(session_fixture.id)
    assert [item.text for item in report.transcript] == ["First", "Second", "Third"]
    assert [item.sequence for item in report.transcript] == [1, 2, 3]
    assert report.transcript[0].evidence is not None


def test_repeated_end_returns_same_report(session_fixture):
    first = report_service.finalize(session_fixture.id)
    second = report_service.finalize(session_fixture.id)
    assert first.id == second.id
```

Test PDF and JSON outputs contain subject snapshot, session metadata, Fusion Index/display state, timeline, every transcript sentence, adjacent evidence findings/citations, face findings, voice findings, and warnings. Assert that no section titled `Limitations & Provenance` is rendered.

- [ ] **Step 2: Run tests and verify failure.**

```bash
cd backend && python -m pytest tests/unit/test_report_service.py tests/integration/test_report_api.py tests/integration/test_report_exports.py -q
```

Expected: failures because report service, exporters, and routes are absent.

- [ ] **Step 3: Define immutable report contracts.**

`ReportSnapshot` must contain a copied case subject snapshot, session metadata, final Fusion Snapshot, sorted timeline, all finalized transcript sentences, sentence-linked evidence findings, final face/voice summaries, and warning records. Store the complete JSON payload in the `reports` row at finalization so later mutable tables cannot alter the historical report.

- [ ] **Step 4: Implement report finalization.**

`ReportService.finalize(session_id)` must acquire a transaction lock, return an existing report if present, drain workers with a bounded timeout, stop all workers, collect database records in timestamp/sequence order, create one immutable JSON payload, mark the session `COMPLETED`, and queue export creation. If drain fails, include a warning and still create a reviewable report unless the database snapshot itself cannot be read.

- [ ] **Step 5: Implement JSON and PDF exporters.**

JSON export is UTF-8 with stable keys and a schema version. PDF export uses ReportLab with the Sandstone & Ink print palette and sections in this order:

1. Subject/case snapshot.
2. Session metadata.
3. Final Fusion Index.
4. Unified timeline.
5. Finalized transcript with adjacent evidence findings.
6. Face findings.
7. Voice findings and signal summaries.
8. Warnings and incomplete processing.

Do not render a user-facing `Limitations & Provenance` heading. Export failures create `report_exports.status="FAILED"` with a safe error message and leave the report reviewable.

- [ ] **Step 6: Add report routes and connect End Session.**

```text
GET  /api/reports
GET  /api/reports/{report_id}
GET  /api/reports/{report_id}/status
GET  /api/reports/{report_id}/export/json
GET  /api/reports/{report_id}/export/pdf
POST /api/reports/{report_id}/export/{format}/retry
```

`POST /api/sessions/{id}/end` returns `{ "state": "FINALIZING", "report_id": str }`; progress events move the client to review when `COMPLETED`.

- [ ] **Step 7: Run tests and checkpoint.**

```bash
cd backend && python -m pytest tests/unit/test_report_service.py tests/integration/test_report_api.py tests/integration/test_report_exports.py -q
```

Expected: all report tests pass, including complete transcript coverage, stable exports, no duplicate reports, and no user-facing provenance section.

## Task 10: Build the React application shell, Case Setup, and report management UI

**Files:**
- Create/modify: `frontend/src/lib/api.ts`
- Create: `frontend/src/types/api.ts`
- Create: `frontend/src/types/reports.ts`
- Create: `frontend/src/components/app-shell.tsx`
- Create: `frontend/src/components/status-badge.tsx`
- Create: `frontend/src/components/readiness-check-list.tsx`
- Create: `frontend/src/components/confirmation-dialog.tsx`
- Create: `frontend/src/features/subjects/subject-form.tsx`
- Create: `frontend/src/features/cases/case-picker.tsx`
- Create: `frontend/src/features/documents/pdf-uploader.tsx`
- Create: `frontend/src/pages/case-setup-page.tsx`
- Create: `frontend/src/pages/evidence-reports-page.tsx`
- Create: `frontend/src/pages/report-review-page.tsx`
- Create: `frontend/src/features/reports/report-generation-page.tsx`
- Create: `frontend/src/features/reports/report-review.tsx`
- Create: `frontend/tests/unit/case-setup-page.test.tsx`
- Create: `frontend/tests/unit/pdf-uploader.test.tsx`
- Create: `frontend/tests/unit/report-review.test.tsx`

- [ ] **Step 1: Write frontend tests for the approved workflows.**

Test that Case Setup can create/select a subject, create a case, attach multiple PDFs, display indexing status, render each readiness check with icon/text/status, and disable Start when `can_start` is false. Test the delete dialog names the case and says dependent documents/sessions/reports will be removed. Test report review renders all transcript sentences in chronological order and shows evidence findings beside their sentence.

- [ ] **Step 2: Run frontend tests and verify failure.**

```bash
cd frontend && npm install && npm run test -- --run
```

Expected: failures because page components, API types, and test setup are absent.

- [ ] **Step 3: Add typed API clients and hooks.**

`frontend/src/lib/api.ts` must use same-origin relative URLs and expose typed methods for subjects, cases, documents, readiness, sessions, reports, and system health. Never embed API keys or provider URLs in the frontend. Add request errors with `code`, `message`, and `details`.

- [ ] **Step 4: Build the app shell and Case Setup page.**

Use shadcn Button, Card, Input, Label, Select, Tabs, Badge, Alert, Dialog, Progress, Table, and ScrollArea primitives. The Case Setup flow is visibly staged: subject, case, documents, indexing, readiness, start. Use explicit labels rather than placeholder-only fields. The start button calls the server-side start endpoint and navigates to `/assessment/{session_id}` only after `STARTING` succeeds.

- [ ] **Step 5: Build Evidence & Reports and report generation/review.**

Evidence & Reports includes case/document lists and reports in chronological order. Delete actions require the confirmation dialog. Report generation displays progress and automatically navigates to `/reports/{report_id}` after completion. Report review has export buttons for PDF/JSON and renders the complete immutable snapshot.

- [ ] **Step 6: Apply Sandstone & Ink tokens and accessibility.**

Use semantic tokens only, no raw component-level colors. Every icon-only control has an accessible label; status badges include text and icon; focus rings remain visible; minimum interactive targets are 44px where practical. Add responsive layouts without horizontal page scrolling.

- [ ] **Step 7: Run component tests and build.**

```bash
cd frontend && npm run test -- --run && npm run build
```

Expected: all component tests pass and `frontend/dist` is generated.

## Task 11: Build the live Assessment dashboard and chart interactions

**Files:**
- Create: `frontend/src/hooks/useSessionSocket.ts`
- Create: `frontend/src/hooks/useActiveSession.ts`
- Create: `frontend/src/components/timeline.tsx`
- Create: `frontend/src/components/charts/fusion-meter.tsx`
- Create: `frontend/src/components/charts/signal-chart.tsx`
- Create: `frontend/src/components/charts/chart-table.tsx`
- Create: `frontend/src/features/session/session-controls.tsx`
- Create: `frontend/src/features/session/current-transcript.tsx`
- Create: `frontend/src/features/session/facial-analysis-card.tsx`
- Create: `frontend/src/features/session/voice-analysis-card.tsx`
- Create: `frontend/src/features/session/voice-signals-card.tsx`
- Create: `frontend/src/features/session/evidence-analysis-card.tsx`
- Create: `frontend/src/features/session/fusion-hero.tsx`
- Create: `frontend/src/pages/assessment-page.tsx`
- Create: `frontend/tests/unit/assessment-page.test.tsx`
- Create: `frontend/tests/unit/signal-chart.test.tsx`
- Create: `frontend/tests/integration/session-reconnect.test.tsx`

- [ ] **Step 1: Write dashboard tests for live, paused, and reconnect states.**

Assert that the page has separate accessible regions named Facial Analysis, Voice Analysis, Voice Signals, Evidence Analysis, Current Transcript, Fusion Index, and Session Timeline. Assert that pause hides the image element and retains the last Fusion Index/voice/evidence values. Assert that reconnect first replaces state with the server snapshot and does not automatically resume.

- [ ] **Step 2: Run tests and verify failure.**

```bash
cd frontend && npm run test -- --run assessment-page session-reconnect signal-chart
```

Expected: failures because dashboard components and socket hooks are absent.

- [ ] **Step 3: Implement the WebSocket hook and state reducer.**

`useSessionSocket(sessionId)` must:

1. Fetch `GET /api/sessions/{id}` for the initial snapshot.
2. Open `WS /ws/sessions/{id}` using the current page protocol/host.
3. Replace state from the first server snapshot after reconnect.
4. Apply versioned event payloads in order.
5. Close and retry with bounded backoff.
6. Call the pause/recovery API path on disconnect only through the server's session contract; never resume automatically.

Use a reducer with stable `lastKnown` modality values, `cameraVisible` derived from `LIVE`, and explicit `sessionState`.

- [ ] **Step 4: Implement the horizontal dashboard layout.**

Use a CSS grid designed for desktop monitor proportions:

```text
header: Fusion hero | session controls | case/session identity
main:   face + transcript | voice analysis + voice signals | evidence analysis
footer: unified session timeline spanning all columns
```

The face panel is visually largest but webcam-sized. The transcript card is directly below it. Voice Analysis and Voice Signals are separate cards. Evidence Analysis is separate from transcript. On narrow screens, stack in the same hierarchy without horizontal scrolling.

- [ ] **Step 5: Implement the Fusion hero and signal chart.**

Fusion hero renders a hero figure/meter when `fusion_index` exists and a clearly labeled `Inconclusive`/`Unavailable` state when it does not. It must never call the value a proof or certainty.

Voice Signals shows one selected signal at a time. `SignalChart` uses one y-axis, stable series color, a nearest-time crosshair, a tooltip on hover/focus, and a `ChartTable` twin with timestamp/value rows. Tooltips must not be the sole way to read a value. Use Recharts only for the plot; render the table as semantic HTML.

- [ ] **Step 6: Implement face stream visibility and controls.**

The face `<img>` points to the session-scoped FastAPI MJPEG endpoint only in `LIVE`. In `PAUSED`, `DISCONNECTED`, or any non-live state, unmount/hide the image and show “Camera paused — last analysis values retained.” Start, Pause, Resume, and End buttons call REST commands, show loading/error states, and prevent duplicate commands.

- [ ] **Step 7: Implement timeline and cautious modality wording.**

Timeline events are chronological and use icon plus label, not color alone. Modality cards use labels such as signal, supported, conflicted, mixed, and inconclusive. Do not render “lie detector,” “proof,” or “certainty” as UI claims.

- [ ] **Step 8: Run dashboard tests and build.**

```bash
cd frontend && npm run test -- --run && npm run build
```

Expected: all dashboard tests pass and the static bundle builds.

## Task 12: Build System & Analytics and complete application routing

**Files:**
- Create: `backend/app/services/analytics_service.py`
- Create: `backend/app/api/analytics.py`
- Create: `frontend/src/features/analytics/health-grid.tsx`
- Create: `frontend/src/pages/system-analytics-page.tsx`
- Modify: `frontend/src/App.tsx`
- Create: `backend/tests/integration/test_analytics_api.py`
- Create: `frontend/tests/unit/system-analytics-page.test.tsx`

- [ ] **Step 1: Write API/UI tests.**

Test that System & Analytics displays database, face model, voice model, camera, microphone, Gemini, Groq, corpus, and active worker statuses with text/icon. Test recent session events and failed readiness checks are visible. Test provider errors are summarized without API keys or raw exception secrets.

- [ ] **Step 2: Run tests and verify failure.**

```bash
cd backend && python -m pytest tests/integration/test_analytics_api.py -q
cd ..\frontend && npm run test -- --run system-analytics-page
```

Expected: failures for analytics routes and page.

- [ ] **Step 3: Implement analytics routes.**

```text
GET /api/system/health
GET /api/system/readiness
GET /api/analytics/sessions/{session_id}
GET /api/analytics/recent-errors
```

Return structured statuses, counts, timestamps, worker state, recent events, data-quality summaries, and sanitized error messages. The page's single filter row, if historical analytics controls are needed, must scope all charts/tables below it; do not add per-card filters.

- [ ] **Step 4: Implement the health grid and analytics page.**

Use semantic status badges and compact tables before charts. Any trend chart must have one axis, stable colors, a legend for multiple series, keyboard-readable tooltips, and a table view. Do not use a donut, pie, dual-axis chart, or color-only status.

- [ ] **Step 5: Register all frontend routes and run tests.**

Routes must include:

```text
/case-setup
/assessment/:sessionId?
/evidence-reports
/reports/:reportId
/system-analytics
```

Run:

```bash
cd backend && python -m pytest tests/integration/test_analytics_api.py -q
cd ..\frontend && npm run test -- --run && npm run build
```

Expected: backend and frontend tests pass and all routes resolve through the FastAPI static fallback.

## Task 13: Add full integration, browser, model, deletion, and one-port verification

**Files:**
- Create: `backend/tests/integration/test_full_case_to_report.py`
- Create: `backend/tests/integration/test_disconnect_recovery.py`
- Create: `backend/tests/integration/test_provider_failure_safety.py`
- Create: `frontend/tests/e2e/truesight-workflow.spec.ts`
- Create: `frontend/playwright.config.ts`
- Create: `scripts/verify_one_port.py`
- Create: `scripts/verify_model_manifest.py`
- Modify: `README.md`
- Modify: `.gitignore`

- [ ] **Step 1: Write the end-to-end backend workflow test with fakes.**

Exercise:

```text
create subject -> create case -> upload two PDFs -> index fake corpus
-> readiness all ready -> start -> transcript current/finalize
-> fake face/voice/evidence observations -> pause -> recover -> resume
-> end -> report -> JSON/PDF -> cascade delete
```

Assert every acceptance criterion in the specification, including all finalized transcript sentences, evidence pairs, immutable subject snapshot, no duplicate report on repeated end, and no remaining dependent rows/artifacts after confirmed case deletion.

- [ ] **Step 2: Write disconnect recovery and provider safety tests.**

Assert that disconnect stops all workers and persists `DISCONNECTED`/`PAUSED`, reconnect returns the last snapshot, and explicit resume is required. Mock Gemini/Groq failure and assert the browser response contains only a safe provider-unavailable message and no key, token, stack trace, or environment value.

- [ ] **Step 3: Add Playwright browser workflow coverage.**

Use mocked backend routes or deterministic fake workers for the browser test so CI does not require a physical camera, microphone, or API key. The browser test must verify:

- Case Setup creates/selects a subject and case.
- Multiple PDFs appear and index status becomes ready.
- A denied readiness item blocks Start with its explanation.
- Ready state navigates to Assessment.
- Assessment has the approved separate cards and transcript position.
- Pause hides the face image and retains displayed values.
- End shows report-generation progress and redirects to report review.
- PDF/JSON download buttons are present.
- Delete confirmation describes cascade effects.

- [ ] **Step 4: Add one-port and manifest verification scripts.**

`scripts/verify_one_port.py` starts `scripts/run_server.py`, checks `/api/health` and `/`, confirms port 8000 accepts requests, and verifies no process was configured for ports 8001, 8002, or 8003 by scanning the application configuration and launcher source. `scripts/verify_model_manifest.py` verifies every production asset exists and hashes match the generated manifest; it fails when training/data/cache files appear under the copied runtime directories.

- [ ] **Step 5: Run the complete verification suite.**

From `D:\Projects\TRUESIGHT`:

```bash
cd backend && python -m pytest -q
cd ..\frontend && npm run test -- --run && npm run build
cd ..
python scripts/verify_model_manifest.py
python scripts/verify_one_port.py
cd frontend && npx playwright test
```

Expected:

- Backend unit, contract, and integration tests pass.
- Frontend unit/integration tests pass.
- Production frontend build succeeds.
- Runtime asset manifest passes.
- One-port verification reports only `127.0.0.1:8000` as the public application port.
- Playwright workflow passes with deterministic fakes.

- [ ] **Step 6: Perform manual hardware/provider verification.**

On the target Windows machine, with `.env` configured by the user and a camera/microphone available:

```bash
cd backend && python scripts/run_server.py
```

Open `http://localhost:8000`, run the full Case Setup flow, verify camera permission/readiness, microphone permission/readiness, PDF indexing, one Start command launching all three modalities, pause/resume, disconnect recovery, end/report redirect, and PDF/JSON downloads. Record any unavailable hardware or provider as a failed verification result; do not claim the live hardware path passed without observing it.

- [ ] **Step 7: Update README and ignore rules.**

Document setup, environment variables, one-port startup, test commands, data directory layout, model manifest behavior, and the fact that the legacy project remains untouched. Add ignores for `backend/data/`, `frontend/dist/`, `.env`, caches, generated exports, and local logs. Do not document or advertise ports 8001–8003 as runtime services.

- [ ] **Step 8: Final checkpoint.**

Run the complete suite again after documentation changes. If Git is available, commit the verified implementation with:

```bash
git add .
git commit -m "feat: deliver single-port multimodal TruSight rebuild\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>"
```

Do not claim completion until the verification commands have actually run and their results are reported.

---

## Spec coverage self-review

- **One public FastAPI port:** Tasks 1 and 13 enforce static serving and port 8000-only startup.
- **Face, voice, evidence together:** Tasks 4–8 define readiness, coordinated workers, adapters, and event flow.
- **Reusable subjects/cases and snapshots:** Task 2 tests immutable case snapshots.
- **Multiple PDFs and reusable corpus:** Tasks 3–4 implement upload, indexing, retrieval, and status.
- **Backend-controlled OpenCV capture:** Task 6 preserves `cv2.VideoCapture`, delayed startup, release, and session-scoped streaming.
- **Session lifecycle:** Task 5 covers all states, rollback, pause, resume, disconnect, recovery, and idempotent end.
- **Paused dashboard values and hidden camera:** Task 11 explicitly tests and implements this behavior.
- **Transcript below face feed:** Task 11 specifies the layout and current/finalized transcript contracts.
- **Separate modality cards and Fusion Index:** Task 11 specifies the exact dashboard regions and cautious wording.
- **Voice Signals chart rules:** Task 11 includes one signal, one axis, tooltip/focus, stable colors, and a table twin; Task 12 applies the same rules to analytics.
- **Reports:** Task 9 includes chronological complete transcript, evidence adjacency, face/voice findings, warnings, immutable snapshots, generation screen progress, PDF, JSON, and no user-facing Limitations & Provenance heading.
- **Deletion:** Tasks 3 and 10 implement explicit confirmation and cascade cleanup.
- **System & Analytics:** Task 12 implements health, models, permissions, providers, corpus, telemetry, and sanitized errors.
- **Model assets:** Tasks 4, 6, 7, and 13 define explicit runtime allowlists and manifest verification.
- **Testing:** Every slice starts with failing tests, then focused tests, contract tests, integration tests, and final browser verification.
- **Security/safety boundaries:** Tasks 3, 4, 9, 10, and 13 cover safe paths, secret redaction, provider error handling, and no certainty claims.

## Plan self-review

- No unresolved `TBD`, `TODO`, `FIXME`, or vague implementation placeholders remain.
- The same `SessionState`, `SessionWorker`, `FusionSnapshot`, `EvidenceFinding`, and event envelope names are used consistently across tasks.
- The plan intentionally uses a four-route application because the approved design includes Case Setup, Assessment, Evidence & Reports, and System & Analytics; it does not contradict the three primary workflow pages because Case Setup is the required pre-session entry flow.
- All chart requirements are mapped to a concrete chart/table implementation and verification task.
- The plan does not modify the legacy project and excludes training/data/cache artifacts.
- The plan is large but remains one coherent implementation because worker contracts, lifecycle state, and report persistence are shared boundaries; each task has a runnable test checkpoint.
