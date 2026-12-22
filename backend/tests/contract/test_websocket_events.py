import pytest
from fastapi.testclient import TestClient
from app.main import app

def test_websocket_endpoint_structure():
    client = TestClient(app)
    # We test websocket route registration
    routes = [route.path for route in app.routes]
    assert "/ws/sessions/{session_id}" in routes
