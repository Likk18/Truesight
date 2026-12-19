import runpy
import os
import runpy
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import Settings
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
    assert payload["database"] == "ready"


def test_frontend_shell_supports_required_routes_and_assessment_sessions():
    routes = (
        "/",
        "/case-setup",
        "/assessment",
        "/assessment/session-123",
        "/evidence-reports",
        "/reports/example",
        "/system-analytics",
    )

    with TestClient(app) as client:
        responses = [client.get(route) for route in routes]

    assert [response.status_code for response in responses] == [200] * len(routes)
    assert all(response.headers["content-type"].startswith("text/html") for response in responses)


def test_database_url_defaults_under_configured_data_directory(tmp_path: Path):
    configured = Settings(_env_file=None, data_dir=tmp_path)

    assert configured.database_url == f"sqlite:///{(tmp_path / 'truesight.db').as_posix()}"


def test_relative_data_directory_is_anchored_to_project_root(monkeypatch, tmp_path: Path):
    monkeypatch.chdir(tmp_path)
    configured = Settings(_env_file=None, data_dir=Path("./stable-data"))

    project_root = Path(__file__).resolve().parents[3]
    assert configured.database_url == f"sqlite:///{(project_root / 'stable-data' / 'truesight.db').as_posix()}"


def test_camera_source_numeric_environment_values_are_camera_indices():
    assert Settings(_env_file=None, face_camera_source="0").face_camera_source == 0
    assert Settings(_env_file=None, face_camera_source="camera-one").face_camera_source == "camera-one"


def test_server_launcher_always_uses_single_public_port():
    launcher = Path(__file__).resolve().parents[3] / "scripts" / "run_server.py"
    with patch.dict(os.environ, {"PUBLIC_PORT": "9000"}), patch("uvicorn.run") as run:
        runpy.run_path(str(launcher), run_name="__main__")

    assert run.call_args.args == ("app.main:app",)
    assert run.call_args.kwargs == {
        "host": "127.0.0.1",
        "port": 8000,
        "reload": False,
    }
