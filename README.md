<div align="center">

# 👁️ TRUSIGHT
### Multimodal Forensic Intelligence & Truth Verification Workbench

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React%20%2B%20TypeScript-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev)
[![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-8E75C2?style=for-the-badge&logo=googlegemini&logoColor=white)](https://aistudio.google.com)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0075FF?style=for-the-badge&logo=google&logoColor=white)](https://developers.google.com/mediapipe)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-blue?style=for-the-badge)](https://github.com/Likk18/Truesight)

<p align="center">
  <strong>A unified, single-port investigative intelligence platform combining real-time facial micro-cue extraction, vocal acoustic analysis with live speech transcription, and AI-driven PDF evidence contradiction checking—all inside one self-contained dashboard on port <code>8000</code>.</strong>
</p>

[Core Capabilities](#-core-capabilities) • [System Architecture](#-system-architecture) • [Evidence & RAG Engine](#-text--evidence-contradiction-engine-gemini--groq-rag) • [Quick Start](#-quick-start) • [API Reference](#-api-reference) • [Directory Layout](#-directory-structure)

---

</div>

## 📌 Executive Summary

**TRUSIGHT** bridges the gap between physiological cues, vocal acoustics, and documentary evidence consistency. Rather than relying on any single indicator or juggling multiple microservices, investigators and researchers get a synchronized tri-modal workspace served from **one FastAPI port (`http://localhost:8000`)**:

1. **Facial Micro-Cue Telemetry**: Real-time landmarking, FACS Action Units (AUs), 3D head pose, gaze, expression recognition, and live explainable observations.
2. **Vocal Acoustic Analysis & Live Transcription**: Glottal measurements (pitch `F0`, local jitter, local shimmer), acoustic deception scoring (`deception_model.pkl`), and parallel speech-to-text transcription.
3. **Text & Evidence Contradiction Analysis (RAG)**: Automated PDF ingestion (with Gemini Vision OCR fallback for scanned documents), cached vector indexing, and real-time semantic cross-referencing with **Groq + Gemini automatic fallback**.

All weights and runtime modules are bundled directly inside `backend/app/legacy/`—no external folders or separate downloads required after cloning.

---

## ⚡ Core Capabilities

### 1. 👁️ Facial Analysis Engine (In-Process Worker)
* **478-Landmark Mesh & Tracking**: MediaPipe FaceLandmarker + BlazeFace short-range detection running in a dedicated background daemon thread.
* **FACS Action Units (AUs)**: Live extraction of facial Action Units rendered over an MJPEG stream with explainable observations shown directly below the feed.
* **3D Head Pose & Gaze**: Perspective-n-Point (PnP) head orientation and gaze-tracking pipeline.
* **Expression & Deception Models**: Bundled PyTorch expression CNN (`expression_cnn.pth`) and facial cue classifiers inside `backend/app/legacy/face/models/`.
* **Headless, Non-Blocking Streaming**: `Content-Length` framed MJPEG stream capped cleanly for smooth browser rendering without freezing.

### 2. 🎙️ Voice Analysis & Live Transcription
* **Acoustic Feature Extraction**: Fundamental frequency pitch variability (`F0`), local **Jitter**, and local **Shimmer** via `praat-parselmouth`, `librosa`, and `soundfile`.
* **Vocal Deception Scoring**: Bundled Random Forest classifier (`deception_model.pkl`) loaded directly via `joblib`.
* **Merged Live Waveform Chart**: Single combined Recharts graph plotting Pitch, Jitter, and Shimmer alongside large live Indicator, Score, and Quality KPI cards.
* **Parallel Transcription**: In-browser 16 kHz mono WAV capture (`3s` windows) processed concurrently with Gemini live transcription, automatically filtering out silence/noise filler.

### 3. 📄 Text & Evidence Contradiction Engine (Gemini + Groq RAG)
* **PDF Case Ingestion**: Drag-and-drop upload with fast local PyMuPDF text extraction and automatic **Gemini Vision OCR fallback** for scanned PDFs.
* **Cached Vector Indexing**: In-memory index caching and semantic chunk retrieval for low-latency live cross-referencing.
* **Resilient Dual-LLM Routing**: Uses Groq for low-latency verification and automatically trips a `429` circuit breaker to fall back seamlessly to Gemini JSON mode.
* **Live Color-Coded Transcripts**: Every meaningful finalized sentence is tagged **Consistent (green)**, **Inconsistent (red)**, or **Neutral (grey)** with an **Inconsistency Index** and plain-English reasoning.

### 4. 📊 Truth Verification Score & Automated PDF Reports
* **Unified Truthfulness Score**: Normalized across active modalities as `1 - mean risk` (`>= 50%` **TRUTHFUL**, `< 50%` **DECEPTIVE**), with compact color-coded `FACE`, `VOICE`, and `EVIDENCE` chips.
* **Automated End-of-Session Reports**: Clicking **End Session** generates a structured report featuring an AI executive summary, vector ReportLab **modality trend graphs**, a **Session Timeline Truth Verification Score chart** (with 50% threshold line), noise-filtered color-coded transcripts, and plain-English event logs.

---

## 🏛️ System Architecture

```text
                                 ┌────────────────────────────────────────────────────┐
                                 │          REACT + TYPESCRIPT DASHBOARD              │
                                 │        Sandstone & Ink UI (frontend/dist)          │
                                 │               http://localhost:8000                │
                                 └─────────────────────────┬──────────────────────────┘
                                                           │
                                                           │ HTTP / REST / MJPEG / WS
                                                           ▼
                                 ┌────────────────────────────────────────────────────┐
                                 │        SINGLE-PORT FASTAPI BACKEND (:8000)         │
                                 │            backend/app/main.py (Uvicorn)           │
                                 │        SQLite Persistence (data/truesight.db)      │
                                 └───────────┬────────────────┬──────────────────┬────┘
                                             │                │                  │
               Daemon Thread / MJPEG         │                │ Parallel Async   │ Background Tasks
                                             ▼                ▼                  ▼
              ┌─────────────────────────────────┐  ┌───────────────────────┐  ┌──────────────────────────────┐
              │       FACE WORKER & PIPELINE    │  │  VOICE & TRANSCRIPT   │  │     EVIDENCE RAG WORKER      │
              │    backend/app/legacy/face/     │  │ backend/app/legacy/   │  │    backend/app/legacy/       │
              │                                 │  │        voice/         │  │          evidence/           │
              │ • MediaPipe 478 Landmarks       │  │ • Parselmouth (F0,    │  │ • PyMuPDF + Vision OCR       │
              │ • PyTorch Expression CNN        │  │   Jitter, Shimmer)    │  │ • Cached Index Retrieval     │
              │ • FACS Action Units & Gaze      │  │ • Librosa + Soundfile │  │ • Groq (429 Circuit Breaker) │
              │ • 3D Head Pose Estimation       │  │ • Deception RF Model  │  │ • Gemini JSON Fallback       │
              │ • Explainable Cue Summaries     │  │ • Gemini Transcribe   │  │ • Inconsistency Index        │
              └────────────────┬────────────────┘  └───────────┬───────────┘  └──────────────┬───────────────┘
                               │                               │                             │
                               └───────────────────────────────┴─────────────────────────────┘
                                                               │
                                                               ▼
                                 ┌────────────────────────────────────────────────────┐
                                 │         FUSION COORDINATOR & EVENT BUS             │
                                 │   Truth Verification Score (1 - mean risk) -> WS   │
                                 │        End-Session AI + ReportLab PDF Export       │
                                 └────────────────────────────────────────────────────┘
```

---

## 📝 Text & Evidence Contradiction Engine (Gemini + Groq RAG)

```text
    [Case PDF] ──────► PyMuPDF / Vision OCR ──────► Cached Vector Index
                                                            │
                                                            ▼
[Live Microphone] ──► Gemini Transcription ──► Noise Filter ──► Excerpt Retrieval ──► Groq / Gemini LLM
                        (3s WAV windows)                         (Top-k Match)       (429 Fallback)
                                                                                           │
                                                                                           ▼
                                                                             [Inconsistency Index + Verdict]
                                                                             [Green / Red / Grey Transcript]
```

### How It Works
1. **Upload Case Evidence**: Drop PDFs (FIRs, resumes, depositions, witness statements) in the **Case Setup** stepper. They auto-index on upload.
2. **OCR Fallback**: If a PDF contains scanned images with no extractable text, TruSight automatically falls back to Gemini Vision OCR.
3. **Noise Filtering**: Silence and filler utterances are stripped before updating the UI transcript or running evidence checks.
4. **Live Contradiction Checks**: Each finalized sentence runs asynchronously against the cached index so live video and audio never stall.
5. **Color-Coded Verdict**: Transcripts appear newest-first, highlighted green (consistent), red (inconsistent), or grey (neutral/insufficient), feeding directly into both the **Truth Verification Score** and the final **PDF report**.

---

## 🚀 Quick Start

### Prerequisites
* **OS**: Windows 10/11 or Linux
* **Python**: `3.11` or `3.12`
* **Node.js**: `18+` and `npm`
* **Hardware**: Webcam and microphone for live assessments
* **API Keys**: A valid `GEMINI_API_KEY` ([get one here](https://aistudio.google.com/apikey)) and optional/recommended `GROQ_API_KEY` for faster evidence & report LLM calls.

---

### Step 1: Clone the Repository
```powershell
git clone https://github.com/Likk18/Truesight.git
cd Truesight
```

### Step 2: Configure `.env`
Place the provided `.env` file in the **repository root** (`Truesight/.env`), or copy `.env.example` and populate your keys:

```powershell
Copy-Item .env.example .env
```

```dotenv
APP_NAME=TruSight
PUBLIC_PORT=8000
DATA_DIR=./data
FACE_CAMERA_SOURCE=0
VOICE_WINDOW_SECONDS=15
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_TEXT_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_LIVE_TRANSCRIPTION_MODEL=gemini-3.5-transcribe-live
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
FRONTEND_DIST=../frontend/dist
```

> **Security:** Never commit `.env` or API keys. `.env` and `.env.*` (except `.env.example`) are ignored by `.gitignore`.

### Step 3: Install Python Dependencies
From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

*(On Linux/macOS: `source .venv/bin/activate`)*

### Step 4: Install & Build the Frontend
```powershell
cd frontend
npm install
npm run build
cd ..
```

### Step 5: Run TruSight
From the repository root (with `.venv` activated):

```powershell
python scripts/run_server.py
```

Open **[http://localhost:8000](http://localhost:8000)** in your browser.

---

## 📊 Dashboard Workflow

| View | Purpose | Key Features |
| :--- | :--- | :--- |
| **Case Setup** | Guided 3-step onboarding | Create/select Subject & Case → Drag-and-drop Evidence PDFs (auto-indexed) → Check Readiness & Start Session. |
| **Live Assessment** | Zero-scroll 1920×1080 workspace | Full-width session controls, MJPEG Facial Analysis & explainable cue strip, **Truth Verification Score** (`FACE`/`VOICE`/`EVIDENCE`), Evidence Analysis card, Voice KPIs + merged Pitch/Jitter/Shimmer chart, newest-first color-coded transcript, and Session Timeline. |
| **Evidence & Reports** | Post-session review & export | AI executive summary, modality & timeline graphs, color-coded transcript cards, plain-English event log, and one-click PDF/JSON download. |
| **System & Analytics** | Health & diagnostics | Worker readiness, model status, session metrics, and recent error log. |

---

## 🌐 API Reference

All endpoints are served from the single FastAPI instance on **port `8000`**:

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `GET /api/health` | `GET` | Basic server health check |
| `GET /api/system/health` | `GET` | Detailed subsystem & active worker health |
| `GET /api/system/readiness` | `GET` | Global model & API key readiness check |
| `GET /api/subjects` · `POST /api/subjects` | `GET`/`POST` | List or create assessment subjects |
| `GET /api/cases` · `POST /api/cases` | `GET`/`POST` | List or create investigation cases |
| `DELETE /api/cases/{case_id}` | `DELETE` | Delete a case and its associated data |
| `POST /api/cases/{case_id}/documents` | `POST` | Upload PDF evidence to a case |
| `POST /api/cases/{case_id}/index` | `POST` | Extract & index case PDFs (with OCR fallback) |
| `GET /api/cases/{case_id}/readiness` | `GET` | Check case readiness before starting a session |
| `POST /api/cases/{case_id}/sessions` | `POST` | Create a new assessment session |
| `POST /api/sessions/{session_id}/start` | `POST` | Start live face/voice/evidence workers |
| `POST /api/sessions/{session_id}/pause` | `POST` | Pause active capture while retaining state |
| `POST /api/sessions/{session_id}/resume` | `POST` | Resume paused capture |
| `POST /api/sessions/{session_id}/end` | `POST` | Stop workers & trigger report generation |
| `GET /api/sessions/{session_id}/face/video-feed` | `GET` | Live MJPEG facial analysis video stream |
| `POST /api/sessions/{session_id}/voice/audio` | `POST` | Submit 16 kHz WAV window for acoustic + transcript analysis |
| `GET /api/sessions/{session_id}/timeline` | `GET` | Truth Verification Score trend & event history |
| `WS /ws/sessions/{session_id}` | `WS` | Real-time bi-directional modality & fusion updates |
| `GET /api/reports` · `GET /api/reports/{report_id}` | `GET` | List or retrieve generated session reports |
| `GET /api/reports/{report_id}/export/pdf` | `GET` | Download formatted vector PDF assessment report |
| `GET /api/reports/{report_id}/export/json` | `GET` | Download raw JSON report payload |

---

## 📁 Directory Structure

```text
TRUESIGHT/
├── requirements.txt                         # Unified Python dependencies
├── .env.example                             # Environment variable template
├── README.md                                # Project documentation
│
├── scripts/
│   ├── run_server.py                        # Single-port launcher (127.0.0.1:8000)
│   ├── verify_one_port.py                   # Verify API + SPA routing on port 8000
│   └── verify_model_manifest.py             # Verify bundled model weights
│
├── backend/
│   ├── requirements.txt                     # References ../requirements.txt
│   ├── pyproject.toml                       # Backend package & pytest config
│   ├── app/
│   │   ├── main.py                          # FastAPI app entry point & static SPA mount
│   │   ├── config.py                        # Pydantic settings loaded from root .env
│   │   ├── api/                             # REST, MJPEG & WebSocket routers
│   │   ├── db/                              # SQLAlchemy models & repositories
│   │   ├── domain/                          # Report rendering (ReportLab) & schemas
│   │   ├── inference/                       # Face, voice, evidence & fusion adapters
│   │   ├── services/                        # Session, report & analytics services
│   │   ├── workers/                         # Face, evidence & fusion background workers
│   │   └── legacy/                          # Bundled runtimes & weights (self-contained)
│   │       ├── face/                        # MediaPipe, PyTorch CNN & AU pipeline
│   │       ├── voice/                       # Parselmouth, Librosa & RF deception model
│   │       └── evidence/                    # RAG, PDF extraction, Groq & Gemini clients
│   └── tests/                               # Unit, integration & contract tests
│
├── frontend/
│   ├── package.json                         # React, Vite, Tailwind, Recharts config
│   ├── src/
│   │   ├── components/                      # Sidebar shell & UI primitives
│   │   ├── features/
│   │   │   ├── cases/                       # Case picker & management
│   │   │   ├── subjects/                    # Subject creation & editing
│   │   │   ├── documents/                   # Drag-and-drop PDF uploader
│   │   │   ├── session/                     # Live assessment cards & charts
│   │   │   └── reports/                     # Report generation & review UI
│   │   ├── hooks/                           # Audio capture & WebSocket hooks
│   │   └── pages/                           # Case Setup, Assessment & Analytics pages
│   └── dist/                                # Compiled SPA served by FastAPI (gitignored)
│
└── data/                                    # Runtime SQLite DB, uploads, PDFs (gitignored)
```

---

## 🧪 Development & Verification

```powershell
# Backend tests
cd backend
python -m pytest
cd ..

# Frontend dev server (hot reload), tests & production build
cd frontend
npm run dev
npm test
npm run build
cd ..

# Utility verification scripts
python scripts/verify_one_port.py
python scripts/verify_model_manifest.py
```

---

## 🔧 Troubleshooting

* **Frontend edits not reflected on `:8000`:** Re-run `npm run build` in `frontend/` to refresh `frontend/dist`.
* **Blank webcam feed:** Ensure no other app holds the camera, and try changing `FACE_CAMERA_SOURCE=1` in `.env`.
* **Microphone permission denied:** Open via `http://localhost:8000` or `http://127.0.0.1:8000` and allow mic access in browser settings.
* **Groq `429` rate limit errors:** TruSight automatically trips its circuit breaker and falls back to Gemini; confirm `GEMINI_API_KEY` is valid and has quota.
* **Scanned PDF fails to index:** Ensure `GEMINI_API_KEY` is set so Vision OCR can extract text from image-based pages.

---

## 🔬 Scientific & Forensic Disclaimer

> [!WARNING]
> **RESEARCH & PROTOTYPE NOTICE**: TRUSIGHT is an experimental multimodal assessment workbench.
>
> 1. **Not Calibrated Proof**: Physiological cues (pitch shifts, jitter, blink rate, Action Units, gaze aversion) can reflect stress, cognitive load, fatigue, neurodiversity, or environment rather than deception.
> 2. **Not Standalone Evidence**: Scores and contradiction assessments must **never** be used as the sole basis for legal, employment, judicial, or consequential decisions.
> 3. **Human Review Required**: All outputs and generated PDF reports require careful review by qualified human investigators.

---

## 🤝 Contributing

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/YourFeature`).
3. Commit your changes (`git commit -m "Add YourFeature"`).
4. Push to the branch (`git push origin feature/YourFeature`).
5. Open a Pull Request.

---

<div align="center">
  <sub>Built for multimodal forensic research, evidence verification, and real-time assessment.</sub>
</div>
