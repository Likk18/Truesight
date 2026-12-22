import pytest
from fastapi.testclient import TestClient
from app.main import app


def test_face_stream_endpoint_rejects_inactive_session():
    with TestClient(app) as client:
        response = client.get("/api/sessions/nonexistent-session/face/video-feed")
        assert response.status_code in [404, 409]
