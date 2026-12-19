# TruSight Rebuild Design Specification

- **Date:** 2026-12-19
- **Status:** Approved design; implementation plan pending user review
- **Project root:** `D:\Projects\TRUESIGHT`
- **Legacy reference:** `D:\Projects\TS\UI\truesight-ai-system`

## 1. Purpose and scope

TruSight will be rebuilt as a polished, single-user local webpage for multimodal assessment using the existing face, voice, transcript, document/evidence, Gemini, Groq, and fusion capabilities. The rebuild replaces the legacy proxy-centric, multi-process public architecture and static dashboard without modifying the legacy project.

The first implementation will support all three modalities together:

- Face analysis using backend-controlled OpenCV capture and the existing facial inference pipeline.
- Voice analysis and transcript generation using the existing voice capabilities.
- Evidence analysis from a reusable case corpus containing multiple PDFs, with Gemini/Groq integrations retained.

The application will expose exactly one public HTTP/WebSocket port:

```text
http://localhost:8000
```

Internal background workers and threads are allowed, but modality services will not expose separate public ports.

### In scope

- Subject profiles and reusable cases.
- Case-level subject snapshots for historical integrity.
- Multiple PDF upload, local storage, and indexing.
- Explicit readiness checks before session start.
- Coordinated face, voice, and evidence session lifecycle.
- Live dashboard updates over WebSocket.
- Pause, resume, disconnect recovery, and report finalization.
- Chronological report review with PDF and JSON exports.
- Persistent local SQLite and filesystem storage.
- React/TypeScript/Vite frontend with Tailwind and shadcn/ui.
- Sandstone & Ink light visual system.

### Out of scope for the first implementation

- Multi-user authentication or remote deployment.
- Electron or native desktop packaging.
- Public modality microservices.
- New model training or dataset preparation.
- New model research beyond adapting the existing production inference code.
- Dark mode.
- User-facing Limitations & Provenance report section.

## 2. Product structure

The application has four navigable product areas. The first three are the primary user-facing pages; System & Analytics is the operational fourth area requested for diagnostics and analytics.

### 2.1 Case Setup

Case Setup is the required pre-session workflow:

1. Create or select a reusable subject profile.
2. Enter or edit subject name, age, reference label, and optional superficial context.
3. Create a case from the selected subject.
4. Snapshot the subject details into the case.
5. Upload one or more PDFs.
6. Index the case corpus.
7. Run readiness checks.
8. Start only when all required modalities and the corpus are ready.

Subject profiles may be reused and edited later. Existing case snapshots are immutable and are not changed when the reusable subject profile changes.

Readiness results identify each check and failure reason, for example:

```text
✓ Face camera ready
✕ Microphone permission denied
✓ Face model loaded
✕ Gemini provider unavailable
✓ Case corpus indexed
```

The Start Session action is blocked while any required check is unavailable, denied, or failed. The UI must state what failed and, where actionable, how to resolve it.

### 2.2 Assessment

Assessment is a horizontal, monitor-like 16:9 workspace. It is a dashboard rather than three unrelated columns.

The layout contains:

- A prominent Fusion Index hero area as the primary result.
- A webcam-sized Facial Analysis card with the backend-provided annotated feed.
- The current transcript sentence directly below the live face feed, including its timestamp and processing state.
- A separate Voice Analysis card for acoustic/behavioral interpretation.
- A separate Voice Signals panel for one selected signal at a time, with tooltip interaction and a table view.
- A separate Evidence Analysis card for support/conflict findings from indexed documents.
- A unified chronological session timeline spanning the workspace.
- Session controls for Start, Pause, Resume, and End.

The face card is larger than the other modality cards but remains an appropriate webcam-sized element rather than an oversized page-filling panel. Voice Analysis, Voice Signals, Evidence Analysis, and transcript content remain distinct concepts and cards.

The dashboard uses cautious language such as **signal**, **indicator**, **supported**, **conflicted**, **truth-leaning**, **mixed**, and **inconclusive**. It may display a prominent Fusion Index because that is the product's central result, but it must not describe the score as calibrated proof or certainty.

### 2.3 Evidence & Reports

Evidence & Reports provides:

- Reusable subject and case lists.
- Case document inventory and indexing status.
- Saved session reports in chronological order.
- Report review with the case snapshot and session metadata.
- Complete finalized transcript sentences in chronological order.
- Transcript-to-evidence findings and citations beside the analyzed sentence.
- Face and voice findings.
- Fusion summary and unified timeline.
- PDF and JSON export actions.
- Explicitly confirmed deletion actions.

Deleting a case cascades to its dependent documents, sessions, transcript sentences, session events, fusion snapshots, and reports. The confirmation dialog must name the case and explain the dependent data that will be deleted. Subject deletion must use the same explicit-confirmation standard and must not silently remove unrelated cases.

Completed reports are immutable historical snapshots. Export files are generated from the stored report snapshot rather than live session state.

### 2.4 System & Analytics

System & Analytics provides operational visibility for the local installation:

- Engine and worker health.
- Model loading/readiness state.
- Camera and microphone availability state.
- Gemini/Groq provider connectivity.
- Case indexing status.
- Session-level telemetry and data-quality indicators.
- Recent errors and failed readiness checks.

This page is diagnostic and operational; it does not change the historical report wording or introduce unsupported claims.

## 3. Visual and interaction design

### 3.1 Sandstone & Ink theme

The first version is light-only and uses the Sandstone & Ink direction:

- Warm sandstone application background.
- Off-white card surfaces.
- Deep ink primary typography.
- Terracotta primary action/accent.
- Deep blue voice accent.
- Muted brown evidence accent.
- Forest green for ready/live states.
- Ochre for warnings.
- Brick for conflicts or serious failures.

Colors are represented through semantic CSS variables and Tailwind/shadcn tokens rather than scattered raw hex values in components. Status colors are paired with text and icons; color is never the only status encoding.

### 3.2 Layout and responsiveness

The Assessment page is optimized for a desktop monitor at 16:9 while remaining usable at narrower widths. It must not require horizontal scrolling. At smaller widths, the dashboard reorganizes into a readable vertical flow while preserving the same information hierarchy.

The shell uses a predictable navigation structure for Case Setup, Assessment, Evidence & Reports, and System & Analytics. Controls have visible labels, accessible focus states, and touch-friendly hit areas where applicable.

Paused camera behavior is explicit:

- All capture and processing stop.
- The webcam image is hidden rather than frozen visibly.
- The dashboard retains the last known metric values and evidence state.
- A paused-camera state explains that capture is paused.
- Resume is explicit.

### 3.3 Charts and visualizations

Visualizations are used only where they communicate change, comparison, or a current signal. A single headline Fusion Index is a hero figure/meter rather than a one-bar chart or donut.

The chart system follows these rules:

- No dual-axis charts.
- One shared filter row above any group of analytics charts; filters scope every chart, statistic, and table below it.
- Tooltips enhance but never gate access to values. Values are also available through direct labels or a table view.
- Keyboard focus exposes the same information as hover.
- Line charts use a nearest-time crosshair and one tooltip listing all series at that time.
- Bar, segment, and point marks have sufficiently large hit areas.
- Legends are present for multi-series charts, with selective direct labeling rather than a number on every point.
- Continuous or dense visualizations include an accessible table twin.
- Series colors remain stable when filtering.
- Status colors are not reused as ordinary data-series colors.
- The palette is validated for light-mode contrast and color-vision separation before implementation is considered complete.

Likely visual forms include:

- Fusion Index: hero figure plus meter and compact trend context where historical values exist.
- Voice Signals: a single selected signal line/area view over time, with a table view and tooltip; the user can switch signal rather than seeing a misleading multi-axis plot.
- Unified timeline: event/interval timeline with modality markers and textual event detail.
- Analytics comparisons: small multiples, single-axis bars, or tables depending on the data question.

## 4. Architecture

The rebuilt application is a modular FastAPI monolith with internal workers:

```text
FastAPI :8000
│
├── Static React application shell
├── Subject and case management
├── Document upload and indexing
├── Readiness coordinator
├── Session state manager
├── Face worker
├── Voice worker
├── Transcript coordinator
├── Evidence worker
├── Fusion coordinator
├── Report generator
├── PDF and JSON exporters
├── SQLite persistence
├── Local artifact storage
└── WebSocket event manager
```

### 4.1 Backend module boundaries

Each module has one primary responsibility and communicates through typed Python contracts:

- **API layer:** validates HTTP/WebSocket requests and maps them to application services. It does not contain model logic.
- **Subject service:** manages reusable subject profiles.
- **Case service:** creates cases, snapshots subject details, manages lifecycle, and coordinates cascade deletion.
- **Document service:** accepts PDFs, stores metadata and files, and invokes indexing.
- **Readiness service:** runs independent preflight checks and returns structured check results.
- **Session manager:** owns the session state machine, lifecycle transitions, disconnect handling, and worker coordination.
- **Face worker:** adapts the existing backend-controlled OpenCV capture and facial pipeline.
- **Voice worker:** adapts acoustic analysis and audio/transcript production.
- **Transcript coordinator:** persists finalized sentences and emits current-sentence events.
- **Evidence worker:** retrieves from the indexed case corpus and evaluates finalized transcript sentences using retained Gemini/Groq integrations.
- **Fusion coordinator:** normalizes modality observations into one canonical Fusion Snapshot.
- **Report service:** finalizes an immutable report snapshot and creates export artifacts.
- **Event manager:** publishes typed session events to connected WebSocket clients.

Model and provider failures are isolated to the affected readiness check or worker. A session cannot start if a required modality is unavailable, but a running session must emit a clear failure event if a worker later becomes unhealthy and transition according to the state-machine rules below.

### 4.2 Face capture migration

The current OpenCV backend-controlled capture strategy is preserved and moved behind the internal Face worker:

- OpenCV opens the configured source through `cv2.VideoCapture`.
- Camera initialization occurs only after a session passes readiness and Start Session is accepted.
- The existing production `PipelineOrchestrator` and required inference modules are reused or adapted rather than rewritten unnecessarily.
- The existing dual-rate behavior is retained where practical: responsive frame publication and separate inference processing.
- The latest annotated JPEG is exposed through the single FastAPI process, either as an MJPEG stream or an equivalent authenticated session-scoped stream endpoint.
- Camera resources are released on pause, disconnect, end, failure, and application shutdown.

Only production model assets, required inference code, and required configuration are copied from the legacy project. Datasets, training scripts, caches, generated outputs, and experimental artifacts are not copied.

## 5. Session lifecycle and data flow

### 5.1 Session states

The session state machine uses these states:

```text
PREPARING → READY → STARTING → LIVE ⇄ PAUSED
                              │       │
                              │       └── DISCONNECTED
                              ↓
                         FINALIZING → COMPLETED
                              │
                              └────────→ FAILED
```

- **PREPARING:** case exists but indexing/readiness is incomplete.
- **READY:** required case corpus and modality checks pass.
- **STARTING:** workers are being initialized after the Start Session command.
- **LIVE:** all required workers are active and events are being published.
- **PAUSED:** all capture and processing are stopped; last dashboard values remain available.
- **DISCONNECTED:** browser connection was lost; capture is automatically paused and state is retained. Reconnection does not automatically resume processing.
- **FINALIZING:** workers are stopped, pending transcript/evidence work is drained, and the report snapshot is assembled.
- **COMPLETED:** report is available for review and export.
- **FAILED:** session cannot continue or finalize normally; the UI receives actionable error details.

Valid transitions are enforced by the Session manager. Invalid commands return a typed error and do not partially change the session.

### 5.2 Start flow

1. The client creates or selects a case.
2. PDFs are uploaded and indexed.
3. The client requests readiness checks.
4. The server returns structured check results for camera, microphone/audio, face model, voice model, evidence provider, and indexed corpus.
5. The client submits Start Session only if all required checks pass.
6. The Session manager creates the session record and starts the Face, Voice, Transcript, Evidence, and Fusion workers as one coordinated operation.
7. Worker startup acknowledgements are collected before the session becomes LIVE.
8. The server sends an initial snapshot so the Assessment page is populated from persisted state rather than placeholders.

If startup fails, the server stops already-started workers, records the failure, and returns the failed checks and cleanup status.

### 5.3 Live flow

- Face frames and observations are produced by the Face worker.
- Voice windows and acoustic observations are produced by the Voice worker.
- Finalized transcript sentences are persisted with timestamps.
- Each finalized sentence is sent to the Evidence worker for retrieval and analysis.
- Modality observations are normalized by the Fusion coordinator.
- The Fusion coordinator writes canonical snapshots and emits live dashboard events.
- The WebSocket sends an initial state followed by typed incremental events.

The current transcript sentence shown on Assessment is the sentence currently being processed for evidence. It includes its timestamp and processing status. Finalized sentences remain in the report even when evidence analysis later fails; the report records the failure alongside that sentence.

### 5.4 Pause, disconnect, and resume

Pause stops all capture and processing workers and persists a pause event. The last values in the dashboard remain visible in the client state and are also recoverable from the server's latest persisted snapshot. The camera preview is hidden while paused.

A browser disconnect is treated as an automatic pause. The server detects loss of the session WebSocket, stops capture and processing, and records a disconnect/pause event. On reconnect, the client requests the active session snapshot. The user must explicitly choose Resume after required checks pass again.

### 5.5 End and report flow

1. The client requests End Session.
2. The Session manager stops capture and processing.
3. Pending finalized transcript/evidence work is drained within a bounded finalization policy.
4. The Fusion coordinator writes the final snapshot.
5. The Report service creates an immutable report snapshot.
6. PDF and JSON export artifacts are generated or queued.
7. The server emits report-generation progress.
8. The UI displays a report-generation screen.
9. On completion, the client automatically navigates to report review.

If an export fails, the report remains reviewable and the failed export is shown with a retry action.

## 6. Persistence and storage

SQLite is the source of truth for application metadata and historical records. Suggested logical entities are:

- `subjects`
- `cases`
- `case_subject_snapshots`
- `documents`
- `document_chunks` or an equivalent index metadata structure
- `sessions`
- `transcript_sentences`
- `session_events`
- `modality_observations`
- `fusion_snapshots`
- `reports`
- `report_exports`

The exact ORM/query layer may be selected in the implementation plan, but persistence contracts must preserve the following invariants:

- Every case references a subject snapshot, not only the mutable subject profile.
- Every transcript sentence belongs to a session and has a stable chronological order and timestamp.
- Every fusion snapshot is associated with a session and has one canonical frontend-facing score representation.
- Completed reports refer to immutable stored snapshots.
- Cascade deletion is transactional for database records and cleans associated filesystem artifacts.

The filesystem stores uploaded PDFs, required audio artifacts, camera snapshots if enabled, generated PDF reports, and JSON exports under an application data directory outside source-controlled code. Secrets, uploaded files, generated data, model caches, and local databases are ignored by version control.

## 7. API and event contracts

The implementation will expose REST and WebSocket contracts under the single FastAPI application. Exact paths may be finalized in the implementation plan, but the responsibilities are fixed.

### 7.1 REST responsibilities

- Subject CRUD and reusable subject listing.
- Case creation, selection, listing, and cascade deletion.
- Subject snapshot retrieval for a case.
- Multi-file PDF upload, document listing, indexing request, and indexing status.
- Readiness check request and result retrieval.
- Session creation/start, pause, resume, end, and active-session recovery.
- Report listing, report detail, report generation status, and export download.
- System health and analytics queries.

All mutating endpoints return typed success/error payloads with stable identifiers and current resource state. Errors identify the failed operation and actionable details without leaking provider secrets.

### 7.2 WebSocket responsibilities

The session channel is session-scoped, for example:

```text
WS /ws/sessions/{session_id}
```

The server sends an initial snapshot followed by typed events such as:

- `session_state`
- `face_frame_ready`
- `face_observation`
- `voice_observation`
- `voice_signal_window`
- `transcript_current`
- `transcript_finalized`
- `evidence_processing`
- `evidence_finding`
- `fusion_snapshot`
- `timeline_event`
- `readiness_changed`
- `worker_error`
- `report_progress`
- `session_error`

Events include a session identifier, server timestamp, event type, and payload version. The client must tolerate reconnects by replacing its in-memory state with the server's latest snapshot before applying new events.

### 7.3 Canonical Fusion Snapshot

React consumes one normalized Fusion Snapshot rather than choosing among legacy score fields. It includes:

- Canonical Fusion Index value and display state.
- Confidence or sufficiency state where available.
- Per-modality signal values and statuses.
- Eligible and excluded modalities.
- Exclusion reasons.
- Evidence sufficiency.
- Agreement/conflict summary.
- Human-readable cautious rationale.
- Timestamp and source observation references.

The contract must preserve the legacy scoring behavior where it remains appropriate, but must not expose ambiguous parallel score fields as competing primary results. Unsupported or unavailable values are represented explicitly as unavailable/inconclusive rather than fabricated.

## 8. Report content

Reports are chronological and contain:

1. Subject and case snapshot.
2. Session metadata.
3. Final Fusion Index and its cautious interpretation.
4. Unified session timeline.
5. Every finalized transcript sentence in chronological order.
6. Evidence findings and citations adjacent to the corresponding analyzed sentence.
7. Face findings.
8. Voice findings and selected signal summaries.
9. Warnings for unavailable, denied, failed, or incomplete data.
10. PDF and JSON export controls in the review UI.

There is intentionally no user-facing section titled **Limitations & Provenance**. Necessary warnings, failed checks, unavailable modalities, and incomplete processing are still shown in the relevant report sections so that the report does not imply that missing data was successful.

## 9. Error handling and safety boundaries

- Start is blocked when a required modality, provider, model, or indexed corpus is unavailable or denied.
- Readiness failures are specific, visible, and persisted with the session/case context where relevant.
- Worker failures emit typed events and are written to session diagnostics.
- Browser disconnect automatically pauses capture and processing.
- Pause never replaces the dashboard values with misleading zeroes or placeholders.
- End is idempotent; repeated end commands do not create duplicate reports.
- Report generation failures leave the session and report status inspectable and retryable.
- Deletion requires explicit confirmation and clearly describes cascade effects.
- API keys and provider errors are not exposed to the browser.
- Local artifacts are stored outside source control, and path handling prevents uploads from escaping the application data directory.
- The UI uses cautious interpretation language and does not claim certainty or calibrated deception detection.

## 10. Implementation slices

The implementation will proceed as vertical slices, validating an end-to-end path at each stage rather than building an isolated backend and frontend in separate long phases.

1. **Foundation:** project structure, FastAPI shell, React/Vite app, one-port serving, configuration, SQLite bootstrap, base design tokens.
2. **Subjects, cases, and documents:** reusable profiles, snapshots, cases, multi-PDF upload, local storage, deletion foundations.
3. **Indexing and readiness:** PDF indexing, corpus status, camera/audio/model/provider preflight, explicit failure UI.
4. **Session lifecycle:** state machine, persistence, worker interfaces, start/pause/resume/disconnect/end, recovery.
5. **Face migration:** production asset copy, OpenCV capture adaptation, face worker, frame and observation events.
6. **Voice and transcript migration:** voice worker, acoustic windows, finalized/current transcript events, persistence.
7. **Evidence integration:** retained Gemini/Groq integrations, retrieval, sentence evaluation, citations, failure states.
8. **Fusion and live events:** canonical Fusion Snapshot, event manager, Assessment data flow, paused-state restoration.
9. **Reports and exports:** finalization, chronological review, PDF/JSON generation, automatic redirect.
10. **UI completion:** application shell, Case Setup, Assessment dashboard, Evidence & Reports, System & Analytics, accessible interaction polish.
11. **Integration verification:** one-port startup, model compatibility, session recovery, worker contracts, export and deletion tests, browser workflow verification.

The detailed file-by-file execution order, test commands, and subagent boundaries will be produced in the implementation plan after this specification is reviewed.

## 11. Acceptance criteria

The rebuild is ready for first-version acceptance when:

- Starting the new project exposes the application only on port 8000.
- A user can create/reuse a subject, create a case snapshot, upload multiple PDFs, index them, and see readiness results.
- Start is blocked with explicit explanations when any required modality is denied or unavailable.
- A successful start launches face, voice, and evidence processing together.
- The Assessment page presents the approved monitor-like dashboard with separate modality analysis cards, webcam-sized face feed, current transcript below the feed, Voice Signals separate from Voice Analysis, Evidence Analysis, Fusion Index hero, and unified timeline.
- Pause hides the camera, stops all modalities, and preserves the last displayed values.
- Browser disconnect pauses capture and reconnect restores the active session without automatic resume.
- End finalizes a chronological report containing every finalized transcript sentence and corresponding evidence findings where available.
- The UI automatically moves from report generation to report review.
- PDF and JSON exports can be downloaded.
- Deletion requires confirmation and case deletion cascades through dependent records and artifacts.
- Refresh/reconnect recovers the active session state.
- System & Analytics reports meaningful health/readiness information.
- Tests cover lifecycle transitions, readiness gating, snapshot integrity, event contracts, report completeness, exports, and cascade deletion.
- The visual system uses the Sandstone & Ink tokens and chart interaction/accessibility rules defined above.
