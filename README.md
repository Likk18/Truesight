# TruSight

TruSight is a single-port, multimodal truth-verification and assessment workbench combining **facial cue analysis**, **voice acoustics & live transcription**, and **PDF evidence cross-referencing** behind a single FastAPI server (`http://localhost:8000`) with a React dashboard and downloadable PDF reports.

> **Disclaimer:** TruSight's scores are cautionary multimodal indicators for investigative review and prototyping—not calibrated proof, legal evidence, or certainty.

---

## Features

- **Single-Port Architecture:** FastAPI serves the REST API (`/api`), WebSocket stream, MJPEG live camera feed, and the compiled React SPA (`frontend/dist`) on port `8000`.
- **Self-Contained Models:** All runtime code and model weights live directly inside `backend/app/legacy/`—no external folders or separate model downloads are required after cloning.
- **Facial Analysis & Live Feed:** Real-time OpenCV + MediaPipe + PyTorch facial landmark, head-pose, gaze, expression, and Action Unit (AU) pipeline streamed over MJPEG with live explainable observations.
- **Voice Analysis & Live Transcription:** Captures 16 kHz mono audio windows, extracts acoustic features (`librosa`, `praat-parselmouth`, `soundfile`) for pitch, jitter, and shimmer, scores them with the bundled `deception_model.pkl`, and runs live transcription in parallel with Gemini.
- **Evidence Analysis (RAG):** Drag-and-drop PDF upload with PyMuPDF extraction (plus Gemini Vision OCR fallback for scanned PDFs), cached vector indexing, and Groq/Gemini cross-referencing with automatic rate-limit fallback.
- **Truth Verification Score:** Unified truthfulness score (`1 - mean risk`) normalized across active modalities (`>= 50%` **TRUTHFUL**, `< 50%` **DECEPTIVE**), with color-coded modality chips and noise-filtered, green/red/grey transcript cards.
- **Guided 3-Step Case Setup:** Create subjects, configure cases, upload/index evidence PDFs, and launch live sessions from the sidebar workbench.
- **Automated Reports & PDF Export:** End-of-session report generation with AI executive summary, vector modality trend graphs, session timeline Truth Verification Score chart, plain-English event log, and noise-filtered transcript highlights.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.11 / 3.12, FastAPI, Uvicorn, SQLAlchemy 2 (SQLite via `aiosqlite`), Pydantic Settings |
| **AI & APIs** | Google Gemini (`google-genai`), Groq (`groq`) |
| **Vision / Face** | OpenCV, MediaPipe, PyTorch, Torchvision, `timm`, PyYAML, Pillow |
| **Audio / Voice** | `librosa`, `soundfile`, `praat-parselmouth`, `scikit-learn`, `pandas`, `joblib`, NumPy, SciPy |
| **Docs & Reports** | PyMuPDF, ReportLab |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React |

---

## Project Structure

```text
TRUESIGHT/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routes, WebSocket, MJPEG face stream
│   │   ├── db/             # SQLAlchemy models & repositories
│   │   ├── domain/         # Domain logic & PDF report rendering
│   │   ├── inference/      # Face, voice, evidence & fusion pipelines
│   │   ├── legacy/         # Bundled face, voice & evidence runtimes + model weights
│   │   ├── services/       # Session, report & analytics services
│   │   ├── workers/        # Background modality workers & fusion coordinator
│   │   ├── config.py       # Pydantic settings loaded from root .env
│   │   └── main.py         # FastAPI app entry point & static SPA mount
│   ├── tests/              # Unit, integration & contract tests
│   ├── pyproject.toml
│   └── requirements.txt    # References ../requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Sidebar shell & shared UI primitives
│   │   ├── features/       # Cases, subjects, documents, session & reports
│   │   └── pages/          # Case Setup, Assessment, Reports & Analytics pages
│   ├── package.json
│   └── dist/               # Production build served by FastAPI (gitignored)
├── scripts/
│   ├── run_server.py       # Launches the single-port server on 127.0.0.1:8000
│   ├── verify_one_port.py
│   └── verify_model_manifest.py
├── requirements.txt        # Unified Python dependencies
├── .env.example            # Template for environment variables
└── data/                   # Runtime SQLite DB, uploads, indexes & PDFs (gitignored)
```

---

## Prerequisites

- **Python** `3.11` or `3.12`
- **Node.js** `18+` and `npm`
- **Webcam & Microphone** for live assessments
- **API Keys:** A valid `GEMINI_API_KEY` (and optional/recommended `GROQ_API_KEY` for faster evidence cross-referencing and report summaries)

---

## Quick Start

### 1. Clone the Repository

```powershell
git clone https://github.com/Likk18/Truesight.git
cd Truesight
```

### 2. Add the `.env` File

Place the provided `.env` file in the **repository root** (`Truesight/.env`), or copy `.env.example` and fill in your keys:

```powershell
Copy-Item .env.example .env
```

> **Security:** Never commit `.env` or API keys to Git. `.env` and `.env.*` (except `.env.example`) are ignored by `.gitignore`.

### 3. Install Python Dependencies

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

*(On macOS/Linux, activate the virtual environment with `source .venv/bin/activate`.)*

### 4. Install & Build the Frontend

```powershell
cd frontend
npm install
npm run build
cd ..
```

### 5. Run TruSight

From the repository root (with `.venv` activated):

```powershell
python scripts/run_server.py
```

Open **[http://localhost:8000](http://localhost:8000)** in your browser.

---

## Environment Variables

All settings are read from `.env` in the repository root via `backend/app/config.py`:

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `TruSight` | Application display name |
| `PUBLIC_PORT` | `8000` | Single port used by FastAPI |
| `DATA_DIR` | `./data` | Directory for SQLite DB, uploads, indexes, and reports |
| `DATABASE_URL` | `sqlite:///./data/truesight.db` | Optional SQLAlchemy database URL override |
| `FACE_CAMERA_SOURCE` | `0` | Webcam device index (or video path/URL) |
| `VOICE_WINDOW_SECONDS` | `15` | Rolling voice analysis window size |
| `PDF_MAX_SIZE_BYTES` | `26214400` | Maximum PDF upload size (25 MB) |
| `GEMINI_API_KEY` | *(required)* | Google Gemini API key (transcription, OCR, fallback LLM) |
| `GEMINI_TEXT_MODEL` | `gemini-3.5-flash-lite` | Gemini model for evidence analysis & summaries |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` | Gemini embedding model |
| `GEMINI_LIVE_TRANSCRIPTION_MODEL` | `gemini-3.5-transcribe-live` | Gemini model for live speech transcription |
| `GROQ_API_KEY` | *(optional)* | Groq API key for low-latency evidence & report LLM calls |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Groq model identifier |
| `FRONTEND_DIST` | `../frontend/dist` | Path to compiled frontend build (relative to `backend/`) |

---

## Usage Workflow

1. **Case Setup**
   - Create a new case or pick an existing one from the sidebar.
   - Add or select a **Subject**.
   - Upload case evidence PDFs (auto-indexed on drop; scanned PDFs fall back to Gemini OCR).
   - Verify readiness and click **Start Session**.
2. **Live Assessment**
   - Monitor the **Live Assessment** hero bar (Pause / Resume / End Session).
   - Review real-time **Facial Analysis & Feed**, **Truth Verification Score** (with `FACE`, `VOICE`, `EVIDENCE` chips), **Evidence Analysis** (inconsistency index & current statement), **Voice Signals** (KPI cards + merged Pitch/Jitter/Shimmer chart), **Current Transcript** (noise-filtered, newest-first, color-coded by consistency), and the **Session Timeline**.
3. **Evidence & Reports**
   - Clicking **End Session** automatically generates an assessment report.
   - Review the AI executive summary, modality & timeline graphs, color-coded transcript findings, and plain-English timeline log.
   - Download the formatted **PDF report** anytime.

---

## Development & Testing

### Backend Tests

```powershell
cd backend
python -m pytest
cd ..
```

### Frontend Dev Server & Tests

```powershell
cd frontend
npm run dev     # Vite dev server with hot reload
npm test        # Vitest suite
npm run build   # Type-check & build into frontend/dist
cd ..
```

### Utility Scripts

```powershell
python scripts/verify_one_port.py       # Confirm single-port API + SPA routing
python scripts/verify_model_manifest.py # Verify bundled model assets
```

---

## Troubleshooting

- **Frontend changes not showing on `http://localhost:8000`:** Re-run `npm run build` inside `frontend/` so `frontend/dist` is updated.
- **Camera feed is blank:** Check that no other app is using the webcam and try setting `FACE_CAMERA_SOURCE=1` (or another index) in `.env`.
- **Browser blocks microphone access:** Access the app via `http://localhost:8000` or `http://127.0.0.1:8000` (secure contexts) and grant microphone permission.
- **LLM rate limits (`429`):** TruSight automatically activates a circuit breaker on Groq `429` responses and falls back to Gemini. Make sure `GEMINI_API_KEY` is valid and has quota.
- **Scanned PDF fails to index:** Ensure `GEMINI_API_KEY` is configured so the Vision OCR fallback can extract text.
