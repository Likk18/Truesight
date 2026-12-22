# TruSight Rebuild

TruSight is a single-user multimodal analysis system coordinating face, voice, and document/evidence analysis behind a single FastAPI port (`8000`), with persistent cases, sessions, reports, and a polished React dashboard.

## Architecture

- **Backend:** Python 3.11, FastAPI, Uvicorn, SQLAlchemy 2 (SQLite), PyMuPDF, ReportLab, OpenCV, MediaPipe, PyTorch.
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, shadcn/ui primitives, Lucide icons, Recharts.
- **Single Port:** FastAPI serves both API routes under `/api` and the compiled React SPA from `frontend/dist` on port `8000`. No modality service exposes a separate port.
- **Legacy Source:** `D:\Projects\TS\UI\truesight-ai-system` is used strictly as a read-only source for runtime code and production weights.

## Getting Started

### Backend Setup
```bash
cd backend
pip install -r requirements.txt
python -m pytest
```

### Frontend Setup & Build
```bash
cd frontend
npm install
npm run build
```

### Running the Server
```bash
python scripts/run_server.py
```
Open `http://localhost:8000`.

### Verification Scripts
```bash
python scripts/verify_one_port.py
python scripts/verify_model_manifest.py
```
