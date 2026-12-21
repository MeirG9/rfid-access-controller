import os
import sys
import tempfile
from pathlib import Path

API_DIR = str(Path(__file__).resolve().parent.parent)
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

with tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False) as _tmp:
    _tmp_path = _tmp.name
os.environ["RFID_DB_PATH"] = _tmp_path
os.environ["API_KEY"] = ""

import main as api_main
from fastapi.testclient import TestClient

client = TestClient(api_main.app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_allow_and_scan_valid_uid():
    r_allow = client.post("/api/allow", json={"uid": "a1b2c3d4e5"})
    assert r_allow.status_code == 200
    assert r_allow.json()["stored_uid"] == "A1B2C3D4E5"

    r_scan = client.post("/api/scan", json={"uid": "A1B2C3D4E5"})
    assert r_scan.status_code == 200
    assert r_scan.json() == {"ok": True}

    r_unknown = client.post("/api/scan", json={"uid": "0011223344"})
    assert r_unknown.status_code == 200
    assert r_unknown.json() == {"ok": False}


def test_reject_non_hex_and_xss_payloads():
    for bad in ("<script>x", "ZZZZZZZZZZ", "12345", "A1B2C3D4E5F6"):
        assert client.post("/api/allow", json={"uid": bad}).status_code == 400
        assert client.post("/api/scan", json={"uid": bad}).status_code == 400


def test_recent_returns_entries():
    resp = client.get("/api/recent?limit=5")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


def test_optional_api_key_enforcement(monkeypatch):
    monkeypatch.setattr(api_main, "API_KEY", "unit-test-key")
    assert client.post("/api/scan", json={"uid": "A1B2C3D4E5"}).status_code == 401
    assert (
        client.post(
            "/api/scan",
            json={"uid": "A1B2C3D4E5"},
            headers={"X-API-Key": "wrong"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/scan",
            json={"uid": "A1B2C3D4E5"},
            headers={"X-API-Key": "unit-test-key"},
        ).status_code
        == 200
    )
