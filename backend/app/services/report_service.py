from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from html import escape

from app.db.repositories import Repository
from app.domain.enums import SessionState
from app.domain.reports import (
    ReportSnapshotSchema,
    SubjectSnapshotSchema,
    TranscriptReportItem,
    EvidenceFindingSchema,
    EvidenceExcerptSchema,
    FusionSnapshotSummary,
    TimelineEventSchema,
)
from app.storage.artifacts import ArtifactStore
from app.config import settings
from app.workers.coordinator import WorkerCoordinator, worker_coordinator

logger = logging.getLogger(__name__)


class ReportService:
    def __init__(self, db: Session):
        self.repository = Repository(db)
        self.store = ArtifactStore(settings.data_dir)
        self.coordinator = WorkerCoordinator([])

    def _run_async(self, coro):
        import asyncio
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            try:
                future = asyncio.run_coroutine_threadsafe(coro, loop)
                return future.result(timeout=10)
            except Exception:
                pass
        try:
            return asyncio.run(coro)
        except RuntimeError:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    future = asyncio.run_coroutine_threadsafe(coro, loop)
                    return future.result(timeout=10)
                else:
                    return loop.run_until_complete(coro)
            except Exception:
                pass

    def finalize(self, session_id: str):
        session = self.repository.get_session(session_id)
        case = self.repository.get_case(session.case_id)

        # Check if report already exists for this specific session (idempotency)
        existing_report = None
        for r in case.reports:
            try:
                p = json.loads(r.payload_json or "{}")
                if p.get("session_id") == session_id:
                    existing_report = r
                    break
            except Exception:
                pass
        if existing_report and session.state == SessionState.COMPLETED:
            return existing_report

        # Stop actually registered workers for this session
        registered = worker_coordinator._session_workers.pop(session_id, {})
        if registered:
            try:
                active_coord = WorkerCoordinator(list(registered.values()))
                async def _stop():
                    await active_coord.stop_all()
                self._run_async(_stop())
            except Exception as e:
                logger.warning(f"Error stopping workers during report finalization: {e}")

        self.repository.update_session_state(session_id, SessionState.COMPLETED)
        self.repository.log_session_event(session_id, "SESSION_COMPLETED")

        # Collect data
        snapshot = case.snapshot
        subject_data = SubjectSnapshotSchema(
            name=snapshot.name if snapshot else "Unknown",
            age=snapshot.age if snapshot else None,
            reference_label=snapshot.reference_label if snapshot else None,
            context=snapshot.context if snapshot else None,
        )

        sentences = sorted(session.sentences, key=lambda s: s.sequence)
        observations = session.observations
        evidence_observations = [o for o in observations if o.modality == "evidence"]
        face_observations = [o for o in observations if o.modality == "face"]
        voice_observations = [o for o in observations if o.modality == "voice"]

        # Map evidence findings to sentences or list
        evidence_map = {}
        for obs in evidence_observations:
            try:
                payload = json.loads(obs.payload_json or "{}")
                stmt = payload.get("statement")
                if stmt:
                    evidence_map[stmt] = payload
            except Exception:
                pass

        transcript_items = []
        for s in sentences:
            ev_data = evidence_map.get(s.text)
            ev_finding = None
            if ev_data:
                excerpts = [
                    EvidenceExcerptSchema(
                        document_id=str(exc.get("document_id")) if exc.get("document_id") is not None else None,
                        page_number=exc.get("page_number") or exc.get("page"),
                        chunk_text=exc.get("chunk_text") or exc.get("text"),
                        score=exc.get("score"),
                    )
                    for exc in (ev_data.get("excerpts") or [])
                    if isinstance(exc, dict)
                ]
                ev_finding = EvidenceFindingSchema(
                    statement=ev_data.get("statement"),
                    status=ev_data.get("status", "INSUFFICIENT_EVIDENCE"),
                    mapped_class_label=ev_data.get("mapped_class_label", "Unknown"),
                    inconsistency_index=ev_data.get("inconsistency_index"),
                    excerpts=excerpts,
                    verifier_confidence=ev_data.get("verifier_confidence"),
                    evidence_sufficiency=ev_data.get("evidence_sufficiency", "INSUFFICIENT"),
                    eligible_for_fusion=ev_data.get("eligible_for_fusion", False),
                    exclusion_reason=ev_data.get("exclusion_reason"),
                )
            transcript_items.append(
                TranscriptReportItem(
                    id=s.id,
                    sequence=s.sequence,
                    timestamp=s.timestamp,
                    text=s.text,
                    evidence_status=s.evidence_status,
                    evidence=ev_finding,
                )
            )

        fusion_snaps = session.fusion_snapshots
        latest_fusion = None
        if fusion_snaps:
            last_snap = fusion_snaps[-1]
            try:
                f_data = json.loads(last_snap.payload_json or "{}")
                latest_fusion = FusionSnapshotSummary(
                    fusion_index=f_data.get("fusion_index"),
                    display_state=f_data.get("display_state", "UNAVAILABLE"),
                    modality_signals=f_data.get("modality_signals", {}),
                    agreement=f_data.get("agreement", {}),
                    rationale=f_data.get("rationale"),
                )
            except Exception:
                pass

        timeline_events = [
            TimelineEventSchema(
                event_type=e.event_type,
                payload=e.payload_json,
                timestamp=e.created_at,
            )
            for e in sorted(session.events, key=lambda ev: ev.created_at)
        ]

        report_id = existing_report.id if existing_report else str(uuid.uuid4())

        fusion_series: list[float] = []
        for fs in session.fusion_snapshots:
            try:
                f_obj = json.loads(fs.payload_json or "{}")
                val = f_obj.get("fusion_index")
                if val is not None:
                    f = float(val)
                    if f > 1.0:
                        f = f / 100.0
                    fusion_series.append(round(max(0.0, min(1.0, f)) * 100, 1))
            except Exception:
                pass

        report_snapshot = ReportSnapshotSchema(
            report_id=report_id,
            case_id=case.id,
            case_title=case.title,
            subject=subject_data,
            session_id=session.id,
            session_started_at=session.created_at,
            session_completed_at=datetime.now(timezone.utc),
            fusion=latest_fusion,
            timeline=timeline_events,
            transcript=transcript_items,
            face_findings=[json.loads(o.payload_json) for o in face_observations[-40:] if o.payload_json],
            voice_findings=[json.loads(o.payload_json) for o in voice_observations[-40:] if o.payload_json],
            evidence_findings=[json.loads(o.payload_json) for o in evidence_observations[-40:] if o.payload_json],
            fusion_series=fusion_series[-60:],
            warnings=[],
        )

        # Generate AI narrative summary (Groq primary, Gemini fallback)
        report_snapshot.ai_summary = self._generate_ai_summary(report_snapshot)

        payload_json = report_snapshot.model_dump_json()

        json_rel_path = f"reports/{report_id}.json"
        pdf_rel_path = f"reports/{report_id}.pdf"

        # Write JSON file
        self.store.write_text(json_rel_path, payload_json)

        # Create or update report record
        report = self.repository.create_report(case.id, payload_json, artifact_path=json_rel_path)

        # Add JSON export record
        self.repository.add_report_export(report.id, format="json", status="COMPLETED", artifact_path=json_rel_path)

        # Generate PDF export
        try:
            self._generate_pdf(report_snapshot, self.store.resolve(pdf_rel_path))
            self.repository.add_report_export(report.id, format="pdf", status="COMPLETED", artifact_path=pdf_rel_path)
        except Exception as exc:
            logger.error(f"Failed to generate PDF export for report {report.id}: {exc}")
            self.repository.add_report_export(
                report.id,
                format="pdf",
                status="FAILED",
                artifact_path=pdf_rel_path,
                error_message=str(exc),
            )

        return self.repository.get_report(report.id)

    def _generate_ai_summary(self, snapshot: ReportSnapshotSchema) -> dict:
        import os

        def _norm_pct(val):
            if val is None:
                return "Unavailable"
            f = float(val)
            if f > 1.0:
                f = f / 100.0
            return f"{round(max(0.0, min(1.0, f)) * 100)}%"

        fusion_pct = _norm_pct(snapshot.fusion.fusion_index if snapshot.fusion else None)
        fusion_state = snapshot.fusion.display_state if snapshot.fusion else "UNAVAILABLE"
        transcript_lines = [
            f"#{t.sequence} ({t.timestamp:.1f}s): \"{t.text}\" [Evidence: {t.evidence_status}"
            + (f" — {t.evidence.mapped_class_label}" if t.evidence else "")
            + "]"
            for t in snapshot.transcript[:25]
        ]
        face_summary = (
            f"{len(snapshot.face_findings)} observations; latest verdict={snapshot.face_findings[-1].get('verdict', 'N/A')}, "
            f"expression={snapshot.face_findings[-1].get('expression', 'N/A')}, "
            f"au_score={snapshot.face_findings[-1].get('au_score', 'N/A')}"
            if snapshot.face_findings
            else "No facial observations recorded."
        )
        voice_summary = (
            f"{len(snapshot.voice_findings)} observations; latest verdict={snapshot.voice_findings[-1].get('verdict', 'N/A')}, "
            f"quality={snapshot.voice_findings[-1].get('quality_status', 'N/A')}, "
            f"score={snapshot.voice_findings[-1].get('score', 'N/A')}"
            if snapshot.voice_findings
            else "No voice observations recorded."
        )

        prompt = (
            "You are drafting an objective, cautious multimodal assessment report summary.\n"
            "Use cautious language (signal, indicator, supported, conflicted, mixed, inconclusive). "
            "Never claim certainty or calibrated proof of deception.\n"
            "Return STRICT JSON with keys:\n"
            '  "executive_summary": string (2 concise paragraphs),\n'
            '  "key_observations": array of 3-5 short strings,\n'
            '  "follow_up_questions": array of 2-4 neutral follow-up question strings.\n\n'
            f"Case: {snapshot.case_title}\n"
            f"Subject: {snapshot.subject.name} (ref: {snapshot.subject.reference_label or 'N/A'}, context: {snapshot.subject.context or 'N/A'})\n"
            f"Fusion Index: {fusion_pct} ({fusion_state})\n"
            f"Facial Summary: {face_summary}\n"
            f"Voice Summary: {voice_summary}\n"
            "Transcript & Evidence:\n"
            + ("\n".join(transcript_lines) if transcript_lines else "No finalized transcript sentences.")
        )

        def _parse_json_obj(raw_text: str) -> dict | None:
            raw_text = (raw_text or "").strip()
            if not raw_text:
                return None
            if raw_text.startswith("```"):
                raw_text = raw_text.strip("`").replace("json\n", "", 1).strip()
            start = raw_text.find("{")
            end = raw_text.rfind("}")
            if start >= 0 and end > start:
                return json.loads(raw_text[start : end + 1])
            return None

        # 1. Primary: Groq
        groq_key = settings.groq_api_key or os.getenv("GROQ_API_KEY")
        if groq_key and groq_key != "test-key":
            try:
                from groq import Groq
                client = Groq(api_key=groq_key)
                resp = client.chat.completions.create(
                    model=settings.groq_model,
                    messages=[
                        {"role": "system", "content": "Respond only with valid JSON."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.2,
                    response_format={"type": "json_object"},
                )
                parsed = _parse_json_obj(resp.choices[0].message.content or "")
                if parsed and parsed.get("executive_summary"):
                    parsed["generated_by"] = settings.groq_model
                    return parsed
            except Exception as exc:
                logger.warning("Groq report summary failed: %s", exc)

        # 2. Fallback: Gemini
        gemini_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY")
        if gemini_key and gemini_key != "test-key":
            try:
                from google import genai
                client = genai.Client(api_key=gemini_key)
                resp = client.models.generate_content(
                    model=settings.gemini_text_model,
                    contents=prompt,
                )
                parsed = _parse_json_obj(resp.text or "")
                if parsed and parsed.get("executive_summary"):
                    parsed["generated_by"] = settings.gemini_text_model
                    return parsed
            except Exception as exc:
                logger.warning("Gemini report summary failed: %s", exc)

        # 3. Deterministic fallback
        return {
            "executive_summary": (
                f"This report consolidates multimodal assessment indicators for {snapshot.subject.name} "
                f"under case '{snapshot.case_title}'. The normalized Fusion Index is {fusion_pct} ({fusion_state}), "
                f"incorporating {len(snapshot.face_findings)} facial observations, {len(snapshot.voice_findings)} voice "
                f"observations, and {len(snapshot.transcript)} finalized transcript sentence(s). All metrics are "
                "cautionary indicators and do not establish certainty or calibrated proof."
            ),
            "key_observations": [
                f"Facial analysis: {face_summary}",
                f"Voice analysis: {voice_summary}",
                f"Transcript coverage: {len(snapshot.transcript)} finalized sentence(s) recorded.",
            ],
            "follow_up_questions": [
                "Are there additional documentary records to clarify statements marked inconclusive?",
                "Would a follow-up interview under controlled baseline conditions improve signal sufficiency?",
            ],
            "generated_by": "deterministic-fallback",
        }

    def _generate_pdf(self, snapshot: ReportSnapshotSchema, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=46,
            bottomMargin=46,
        )

        # Sandstone & Ink palette
        INK = colors.HexColor("#201E1C")
        MUTED = colors.HexColor("#665E57")
        TERRACOTTA = colors.HexColor("#B55E44")
        SANDSTONE = colors.HexColor("#F3EDE4")
        CARD = colors.HexColor("#FFFDF9")
        BORDER = colors.HexColor("#DED5C7")
        VOICE = colors.HexColor("#315C7F")
        EVIDENCE = colors.HexColor("#7A6352")

        styles = getSampleStyleSheet()
        normal = styles["Normal"]

        brand_style = ParagraphStyle(
            "Brand", parent=normal, fontName="Helvetica-Bold", fontSize=9, textColor=TERRACOTTA, spaceAfter=4
        )
        title_style = ParagraphStyle(
            "ReportTitle", parent=normal, fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=INK, spaceAfter=4
        )
        subtitle_style = ParagraphStyle(
            "Subtitle", parent=normal, fontName="Helvetica", fontSize=10, leading=14, textColor=MUTED, spaceAfter=12
        )
        h2_style = ParagraphStyle(
            "ReportH2", parent=normal, fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=INK,
            spaceBefore=14, spaceAfter=6
        )
        body_style = ParagraphStyle(
            "ReportBody", parent=normal, fontName="Helvetica", fontSize=9.5, leading=14, textColor=INK, spaceAfter=5
        )
        muted_style = ParagraphStyle(
            "MutedBody", parent=normal, fontName="Helvetica", fontSize=8.5, leading=12, textColor=MUTED, spaceAfter=3
        )
        quote_style = ParagraphStyle(
            "Quote", parent=normal, fontName="Helvetica-Oblique", fontSize=8.5, leading=12, textColor=EVIDENCE, leftIndent=8
        )

        def _fmt_pct(val):
            if val is None:
                return "N/A"
            f = float(val)
            if f > 1.0:
                f = f / 100.0
            return f"{round(max(0.0, min(1.0, f)) * 100)}%"

        def _draw_chrome(canvas, doc_obj):
            canvas.saveState()
            width, height = letter
            # Top accent rule
            canvas.setFillColor(TERRACOTTA)
            canvas.rect(0, height - 6, width, 6, stroke=0, fill=1)
            # Footer
            canvas.setStrokeColor(BORDER)
            canvas.setLineWidth(0.5)
            canvas.line(40, 32, width - 40, 32)
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(MUTED)
            canvas.drawString(40, 20, "TruSight Multimodal Assessment  |  Cautionary Indicators Only — Not Calibrated Proof")
            canvas.drawRightString(width - 40, 20, f"Page {doc_obj.page}")
            canvas.restoreState()

        elements = []

        # Executive Header
        elements.append(Paragraph("TRUSIGHT  •  ASSESSMENT DOSSIER", brand_style))
        elements.append(Paragraph(escape(snapshot.case_title), title_style))
        completed_str = snapshot.session_completed_at.strftime("%Y-%m-%d %H:%M UTC") if snapshot.session_completed_at else "N/A"
        elements.append(Paragraph(
            f"Report ID: {escape(snapshot.report_id[:12])}  &nbsp;|&nbsp;  Session: {escape(snapshot.session_id[:12])}  &nbsp;|&nbsp;  Completed: {escape(completed_str)}",
            subtitle_style
        ))

        # Metadata two-column card
        meta_data = [[
            Paragraph(
                f"<b>SUBJECT SNAPSHOT</b><br/>"
                f"Name: {escape(snapshot.subject.name)}<br/>"
                f"Age: {escape(str(snapshot.subject.age or 'N/A'))} &nbsp;|&nbsp; Ref: {escape(snapshot.subject.reference_label or 'N/A')}<br/>"
                f"Context: {escape(snapshot.subject.context or 'N/A')}",
                body_style
            ),
            Paragraph(
                f"<b>SESSION OVERVIEW</b><br/>"
                f"Started: {escape(snapshot.session_started_at.strftime('%Y-%m-%d %H:%M UTC') if snapshot.session_started_at else 'N/A')}<br/>"
                f"Completed: {escape(completed_str)}<br/>"
                f"Sentences: {len(snapshot.transcript)} &nbsp;|&nbsp; Face Obs: {len(snapshot.face_findings)} &nbsp;|&nbsp; Voice Obs: {len(snapshot.voice_findings)}",
                body_style
            ),
        ]]
        meta_tbl = Table(meta_data, colWidths=[266, 266])
        meta_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), SANDSTONE),
            ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
            ("LINEBEFORE", (1, 0), (1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        elements.append(meta_tbl)
        elements.append(Spacer(1, 12))

        # Fusion & Modality Trend Graphs (replacing static score strip)
        def _to_pct(val):
            if val is None:
                return None
            try:
                f = float(val)
            except (TypeError, ValueError):
                return None
            if f > 1.0:
                f = f / 100.0
            return round(max(0.0, min(1.0, f)) * 100.0, 1)

        def _make_line_chart(title_text: str, values: list[float], stroke_color, fill_color, width: float, height: float, show_threshold: bool = False):
            from reportlab.graphics.shapes import Drawing, Rect, Line, PolyLine, Polygon, Circle, String

            d = Drawing(width, height)
            d.add(Rect(0, 0, width, height, fillColor=CARD, strokeColor=BORDER, strokeWidth=0.75, rx=6, ry=6))
            d.add(String(10, height - 15, title_text, fontName="Helvetica-Bold", fontSize=8.5, fillColor=INK))

            pad_l, pad_r, pad_b, pad_t = 28, 10, 14, 24
            plot_w = width - pad_l - pad_r
            plot_h = height - pad_b - pad_t

            # Horizontal gridlines + Y labels
            for pct in (0, 50, 100):
                y = pad_b + (pct / 100.0) * plot_h
                is_mid = pct == 50 and show_threshold
                d.add(Line(
                    pad_l, y, pad_l + plot_w, y,
                    strokeColor=colors.HexColor("#786F66") if is_mid else BORDER,
                    strokeWidth=0.9 if is_mid else 0.45,
                    strokeDashArray=[3, 2] if (is_mid or pct == 50) else None,
                ))
                d.add(String(4, y - 2.5, f"{pct}%", fontName="Helvetica", fontSize=6.2, fillColor=MUTED))

            if not values:
                d.add(String(pad_l + plot_w / 2, pad_b + plot_h / 2 - 2, "No readings", fontName="Helvetica-Oblique", fontSize=7, fillColor=MUTED, textAnchor="middle"))
                return d

            if len(values) == 1:
                pts = [(pad_l, pad_b + (values[0] / 100.0) * plot_h), (pad_l + plot_w, pad_b + (values[0] / 100.0) * plot_h)]
            else:
                pts = [
                    (pad_l + (i / (len(values) - 1)) * plot_w, pad_b + (max(0.0, min(100.0, v)) / 100.0) * plot_h)
                    for i, v in enumerate(values)
                ]

            poly_fill_pts = [pad_l, pad_b]
            for px, py in pts:
                poly_fill_pts.extend([px, py])
            poly_fill_pts.extend([pad_l + plot_w, pad_b])
            d.add(Polygon(poly_fill_pts, fillColor=fill_color, strokeColor=None))

            line_pts = []
            for px, py in pts:
                line_pts.extend([px, py])
            d.add(PolyLine(line_pts, strokeColor=stroke_color, strokeWidth=1.75))

            last_x, last_y = pts[-1]
            d.add(Circle(last_x, last_y, 2.5, fillColor=stroke_color, strokeColor=CARD, strokeWidth=0.6))
            d.add(String(width - 10, height - 15, f"{values[-1]:.0f}%", fontName="Helvetica-Bold", fontSize=8.5, fillColor=stroke_color, textAnchor="end"))
            return d

        face_series = [v for v in (_to_pct(o.get("score")) for o in snapshot.face_findings) if v is not None]
        voice_series = [v for v in (_to_pct(o.get("score")) for o in snapshot.voice_findings) if v is not None]
        ev_series = [
            v for v in (
                _to_pct(o.get("inconsistency_index"))
                for o in (snapshot.evidence_findings or [])
            ) if v is not None
        ]
        if not ev_series and snapshot.transcript:
            ev_series = [
                v for v in (
                    _to_pct(t.evidence.inconsistency_index if t.evidence else None)
                    for t in snapshot.transcript
                ) if v is not None
            ]

        elements.append(Paragraph("Modality Trend Graphs", h2_style))
        mod_row = Table(
            [[
                _make_line_chart("Facial Risk Trend", face_series, TERRACOTTA, colors.HexColor("#F5E6E1"), 172, 98),
                _make_line_chart("Voice Risk Trend", voice_series, VOICE, colors.HexColor("#E3ECF3"), 172, 98),
                _make_line_chart("Evidence Inconsistency", ev_series, EVIDENCE, colors.HexColor("#EEE7E1"), 172, 98),
            ]],
            colWidths=[177.3, 177.3, 177.3],
        )
        mod_row.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        elements.append(mod_row)

        # Session Timeline Graph (replacing raw event table)
        timeline_series = list(snapshot.fusion_series or [])
        if not timeline_series and snapshot.fusion and snapshot.fusion.fusion_index is not None:
            fv = _to_pct(snapshot.fusion.fusion_index)
            if fv is not None:
                timeline_series = [fv]

        elements.append(Paragraph("Session Timeline — Truth Verification Score Trend", h2_style))
        tl_color = colors.HexColor("#2E7D52") if (timeline_series and timeline_series[-1] >= 50) else colors.HexColor("#B43E32")
        tl_fill = colors.HexColor("#E8F5EE") if (timeline_series and timeline_series[-1] >= 50) else colors.HexColor("#FCECEB")
        elements.append(_make_line_chart(
            "Truth Verification Score Over Session (50% threshold: Deceptive < 50% | Truthful >= 50%)",
            timeline_series,
            tl_color,
            tl_fill,
            532,
            122,
            show_threshold=True,
        ))
        elements.append(Spacer(1, 6))

        # AI Executive Summary
        if snapshot.ai_summary:
            elements.append(Paragraph("Executive Summary & Synthesis", h2_style))
            summary_parts = [Paragraph(escape(str(snapshot.ai_summary.get("executive_summary", ""))), body_style)]
            obs_list = snapshot.ai_summary.get("key_observations") or []
            if obs_list:
                summary_parts.append(Paragraph("<b>Key Observations</b>", body_style))
                for obs in obs_list:
                    summary_parts.append(Paragraph(f"• {escape(str(obs))}", body_style))
            fu_list = snapshot.ai_summary.get("follow_up_questions") or []
            if fu_list:
                summary_parts.append(Paragraph("<b>Suggested Follow-Up Inquiries</b>", body_style))
                for q in fu_list:
                    summary_parts.append(Paragraph(f"• {escape(str(q))}", body_style))
            summary_parts.append(Paragraph(f"Generated via {escape(str(snapshot.ai_summary.get('generated_by', 'AI')))}", muted_style))

            box_tbl = Table([[summary_parts]], colWidths=[532])
            box_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), SANDSTONE),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]))
            elements.append(box_tbl)

        # Cleaned & Color-Coded Transcript & Evidence Verification
        import re as _re
        _fillers = {"ok", "okay", "uh", "uhh", "um", "umm", "hmm", "hm", "ah", "ahh", "yeah", "yes", "no", "hey", "hi", "hello", "noise", "silence"}

        def _is_clean_sentence(txt: str) -> bool:
            raw = (txt or "").strip().lower()
            if not raw or raw in {"<noise>", "[noise]", "<silence>", "[silence]", "none", "n/a"}:
                return False
            cleaned = _re.sub(r"[^a-z0-9\s]", "", raw).strip()
            words = [w for w in cleaned.split() if w]
            meaningful = [w for w in words if w not in _fillers]
            return len(words) >= 3 and len(meaningful) >= 1

        clean_transcript = [item for item in (snapshot.transcript or []) if _is_clean_sentence(item.text)]

        elements.append(Paragraph("Cleaned Transcript & Evidence Verification", h2_style))
        elements.append(Paragraph(
            "<font color='#2E7D52'><b>■ Green</b></font> Consistent / Supported  &nbsp;&nbsp; "
            "<font color='#B43E32'><b>■ Red</b></font> Inconsistent / Contradicted  &nbsp;&nbsp; "
            "<font color='#665E57'><b>■ Grey</b></font> Neutral / Unresolved",
            muted_style,
        ))
        elements.append(Spacer(1, 4))

        if clean_transcript:
            for item in clean_transcript:
                st_upper = (item.evidence_status or "").upper()
                lbl_lower = (item.evidence.mapped_class_label if item.evidence else "").lower()
                if st_upper == "SUPPORTED" or "consistent" in lbl_lower:
                    row_bg = colors.HexColor("#ECFDF3")
                    row_border = colors.HexColor("#2E7D52")
                    tag_color = "#2E7D52"
                elif st_upper == "CONTRADICTED" or "high inconsistency" in lbl_lower or "moderate inconsistency" in lbl_lower:
                    row_bg = colors.HexColor("#FDF2F2")
                    row_border = colors.HexColor("#B43E32")
                    tag_color = "#B43E32"
                else:
                    row_bg = colors.HexColor("#F5F1EB")
                    row_border = BORDER
                    tag_color = "#665E57"

                block = [
                    Paragraph(
                        f"<b>#{item.sequence}  [{item.timestamp:.1f}s]</b>  —  \"{escape(item.text)}\"",
                        body_style,
                    ),
                ]
                status_line = f"<font color='{tag_color}'><b>{escape(item.evidence_status)}</b></font>"
                if item.evidence:
                    status_line += f"  |  Label: {escape(item.evidence.mapped_class_label)}  |  Sufficiency: {escape(item.evidence.evidence_sufficiency)}"
                block.append(Paragraph(status_line, muted_style))
                if item.evidence and item.evidence.excerpts:
                    exc = item.evidence.excerpts[0]
                    if exc.chunk_text:
                        block.append(Paragraph(f"\"{escape(exc.chunk_text[:280])}\" (Page {exc.page_number or '?'})", quote_style))
                card_tbl = Table([[block]], colWidths=[532])
                card_tbl.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), row_bg),
                    ("BOX", (0, 0), (-1, -1), 0.75, row_border),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]))
                elements.append(KeepTogether([card_tbl, Spacer(1, 6)]))
        else:
            elements.append(Paragraph("No substantive transcript sentences remained after noise/filler filtering.", muted_style))

        doc.build(elements, onFirstPage=_draw_chrome, onLaterPages=_draw_chrome)

    def retry_export(self, report_id: str, format: str):
        report = self.repository.get_report(report_id)
        if format not in ("json", "pdf"):
            raise ValueError("Invalid export format")

        payload = report.payload_json or "{}"
        try:
            snapshot_data = json.loads(payload)
            snapshot = ReportSnapshotSchema(**snapshot_data)
        except Exception:
            # fallback minimal snapshot if payload failed
            snapshot = ReportSnapshotSchema(
                report_id=report.id,
                case_id=report.case_id,
                case_title="Case",
                subject=SubjectSnapshotSchema(name="Unknown"),
                session_id="",
                session_completed_at=datetime.now(timezone.utc),
            )

        rel_path = f"reports/{report_id}.{format}"
        if format == "json":
            self.store.write_text(rel_path, payload)
            self.repository.add_report_export(report.id, format="json", status="COMPLETED", artifact_path=rel_path)
        else:
            try:
                self._generate_pdf(snapshot, self.store.resolve(rel_path))
                self.repository.add_report_export(report.id, format="pdf", status="COMPLETED", artifact_path=rel_path)
            except Exception as exc:
                self.repository.add_report_export(report.id, format="pdf", status="FAILED", artifact_path=rel_path, error_message=str(exc))
                raise RuntimeError(f"PDF generation failed: {exc}")

        return self.repository.get_report(report.id)
