"""Integration tests for the FastAPI endpoints."""

import csv
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.tools.db_tools import clear_connection_cache


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def cleanup():
    yield
    clear_connection_cache()


def _make_csv_bytes() -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["city", "population", "area_km2"])
    writer.writerows([
        ["Beijing", 21540000, 16410],
        ["Shanghai", 24870000, 6340],
        ["Guangzhou", 18676000, 7434],
        ["Shenzhen", 17560000, 1997],
    ])
    return buf.getvalue().encode()


class TestHealthEndpoint:
    def test_health(self, client: TestClient):
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"


class TestUploadEndpoint:
    def test_upload_csv(self, client: TestClient):
        csv_bytes = _make_csv_bytes()
        res = client.post(
            "/api/upload",
            files={"file": ("cities.csv", csv_bytes, "text/csv")},
        )
        assert res.status_code == 200
        data = res.json()
        assert "session_id" in data
        assert data["file_name"] == "cities.csv"
        assert data["schema_preview"]["row_count"] == 4

    def test_upload_invalid_type(self, client: TestClient):
        res = client.post(
            "/api/upload",
            files={"file": ("readme.txt", b"hello", "text/plain")},
        )
        assert res.status_code == 400


class TestSessionEndpoints:
    def test_list_sessions(self, client: TestClient):
        csv_bytes = _make_csv_bytes()
        client.post("/api/upload", files={"file": ("a.csv", csv_bytes, "text/csv")})
        res = client.get("/api/sessions")
        assert res.status_code == 200
        sessions = res.json()
        assert len(sessions) >= 1

    def test_get_session(self, client: TestClient):
        csv_bytes = _make_csv_bytes()
        upload_res = client.post("/api/upload", files={"file": ("b.csv", csv_bytes, "text/csv")})
        sid = upload_res.json()["session_id"]
        res = client.get(f"/api/sessions/{sid}")
        assert res.status_code == 200
        assert res.json()["session_id"] == sid

    def test_get_nonexistent_session(self, client: TestClient):
        res = client.get("/api/sessions/does_not_exist")
        assert res.status_code == 404
