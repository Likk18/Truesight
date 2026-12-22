import io
import fitz
import soundfile as sf
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.domain.enums import SessionState


def make_pdf(text: str = "Test document content") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text)
    data = doc.write()
    doc.close()
    return data


def test_voice_and_transcript_endpoints(client):
    # Setup subject, case, and session
    sub_res = client.post("/api/subjects", json={"name": "Test Subject"})
    sub_id = sub_res.json()["id"]

    case_res = client.post("/api/cases", json={"subject_id": sub_id, "title": "Test Case"})
    case_id = case_res.json()["id"]

    # Upload PDF and index case so readiness checks pass
    pdf_bytes = make_pdf("Evidence document for readiness check.")
    client.post(
        f"/api/cases/{case_id}/documents",
        files={"files": ("evidence.pdf", pdf_bytes, "application/pdf")}
    )
    client.post(f"/api/cases/{case_id}/index")

    session_res = client.post(f"/api/cases/{case_id}/sessions")
    session_id = session_res.json()["id"]

    # Generate valid non-silent WAV bytes (sine wave) for testing
    buf = io.BytesIO()
    t = np.linspace(0, 1.0, 16000, endpoint=False)
    samples = 0.5 * np.sin(2 * np.pi * 440 * t, dtype=np.float32)
    sf.write(buf, samples, 16000, format="WAV")
    audio_data = buf.getvalue()

    # Try submitting audio when session is not live
    response = client.post(
        f"/api/sessions/{session_id}/voice/audio",
        files={"file": ("audio.wav", audio_data, "audio/wav")},
        data={"start_seconds": 0.0},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["reason"] == "SESSION_NOT_LIVE"

    # Start session to make it LIVE
    start_res = client.post(f"/api/sessions/{session_id}/start")
    assert start_res.status_code == 200

    # Now submit audio successfully
    response = client.post(
        f"/api/sessions/{session_id}/voice/audio",
        files={"file": ("audio.wav", audio_data, "audio/wav")},
        data={"start_seconds": 1.5},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["accepted"] is True
    assert "observation" in data

    # Test transcript current endpoint
    cur_res = client.post(
        f"/api/sessions/{session_id}/transcript/current",
        json={"text": "Interim speech..."}
    )
    assert cur_res.status_code == 200
    assert cur_res.json()["current"] == "Interim speech..."

    # Test transcript finalize endpoint
    fin_res = client.post(
        f"/api/sessions/{session_id}/transcript/finalize",
        json={"text": "Finalized sentence one.", "timestamp": 10.0}
    )
    assert fin_res.status_code == 200
    fin_data = fin_res.json()
    assert fin_data["sequence"] == 1
    assert fin_data["text"] == "Finalized sentence one."

    # Test duplicate/idempotent finalize within timestamp bucket
    dup_res = client.post(
        f"/api/sessions/{session_id}/transcript/finalize",
        json={"text": "Finalized sentence one.", "timestamp": 10.2}
    )
    assert dup_res.status_code == 200
    assert dup_res.json()["id"] == fin_data["id"]

    # Test GET transcript
    get_res = client.get(f"/api/sessions/{session_id}/transcript")
    assert get_res.status_code == 200
    get_data = get_res.json()
    assert len(get_data["sentences"]) == 1
    assert get_data["sentences"][0]["text"] == "Finalized sentence one."
