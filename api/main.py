"""FastAPI access-control backend with SQLite persistence and strict UID validation."""

import hmac
import os
import re
import sqlite3
import threading
import time
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel

UID_PATTERN = re.compile(r"^[0-9A-F]{10}$")
DB_PATH = os.getenv("RFID_DB_PATH", "data/db.sqlite3")
API_KEY = os.getenv("API_KEY", "").strip()

db_dir = os.path.dirname(DB_PATH)
if db_dir:
    os.makedirs(db_dir, exist_ok=True)

db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.execute("PRAGMA journal_mode=WAL;")
db.execute("CREATE TABLE IF NOT EXISTS allowed(uid TEXT PRIMARY KEY)")
db.execute("CREATE TABLE IF NOT EXISTS scans(ts INTEGER, uid TEXT, ok INTEGER)")
db.commit()

app = FastAPI(title="RFID Access Controller API")
_last: dict[str, Any] = {"ts": 0, "uid": "", "ok": 0}
_lock = threading.Lock()


class UidPayload(BaseModel):
    uid: str


def _normalize_uid(raw_uid: str) -> str:
    uid = raw_uid.strip().upper()
    if not UID_PATTERN.fullmatch(uid):
        raise HTTPException(
            status_code=400,
            detail="uid must be exactly 10 hexadecimal characters (0-9, A-F)",
        )
    return uid


def _verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Enforce X-API-Key header when API_KEY env var is configured."""
    if not API_KEY:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


def _insert_scan(uid: str, ok: int) -> None:
    t = int(time.time())
    with _lock:
        db.execute("INSERT INTO scans(ts,uid,ok) VALUES(?,?,?)", (t, uid, int(ok)))
        db.commit()
        _last.update({"ts": t, "uid": uid, "ok": int(ok)})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/allow", dependencies=[Depends(_verify_api_key)])
async def add_allow(item: UidPayload) -> JSONResponse:
    uid = _normalize_uid(item.uid)
    with _lock:
        db.execute("INSERT OR IGNORE INTO allowed(uid) VALUES(?)", (uid,))
        db.commit()
    return JSONResponse({"ok": True, "stored_uid": uid})


@app.post("/api/scan", dependencies=[Depends(_verify_api_key)])
async def scan(item: UidPayload) -> dict[str, bool]:
    uid = _normalize_uid(item.uid)
    with _lock:
        ok = (
            1
            if db.execute("SELECT 1 FROM allowed WHERE uid=?", (uid,)).fetchone()
            else 0
        )
    _insert_scan(uid, ok)
    return {"ok": bool(ok)}


@app.get("/api/recent", dependencies=[Depends(_verify_api_key)])
async def recent(limit: int = Query(default=10, ge=1, le=100)) -> list[dict[str, Any]]:
    with _lock:
        rows = db.execute(
            "SELECT ts,uid,ok FROM scans ORDER BY ts DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [{"ts": ts, "uid": uid, "ok": bool(ok)} for ts, uid, ok in rows]


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> FileResponse:
    path = os.path.join(os.path.dirname(__file__), "public", "dashboard.html")
    return FileResponse(path)
