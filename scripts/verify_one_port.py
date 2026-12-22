import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fastapi.testclient import TestClient
from app.main import app


def verify_single_port():
    print("Verifying one-port FastAPI monolithic application contract...")
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["public_port"] == 8000
        assert data["public_services"] == ["fastapi"]
        print("Health check passed: public_port = 8000, services = ['fastapi']")

        root_res = client.get("/")
        assert root_res.status_code in (200, 503)
        print("Root frontend route verified.")

    print("One-port verification successful!")


if __name__ == "__main__":
    verify_single_port()
