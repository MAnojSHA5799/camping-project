from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock
from typing import Optional

from models import ResearchSession

DATA_DIR = Path("/tmp/gethyrd_data") if os.getenv("VERCEL") else (Path(__file__).parent / "data")
SESSIONS_FILE = DATA_DIR / "sessions.json"
_lock = Lock()


def _ensure_file() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not SESSIONS_FILE.exists():
        SESSIONS_FILE.write_text("{}", encoding="utf-8")


def load_all_sessions() -> dict[str, ResearchSession]:
    _ensure_file()
    with _lock:
        raw = json.loads(SESSIONS_FILE.read_text(encoding="utf-8") or "{}")
        return {sid: ResearchSession(**payload) for sid, payload in raw.items()}


def get_session(session_id: str) -> Optional[ResearchSession]:
    sessions = load_all_sessions()
    return sessions.get(session_id)


def save_session(session: ResearchSession) -> None:
    _ensure_file()
    with _lock:
        raw = json.loads(SESSIONS_FILE.read_text(encoding="utf-8") or "{}")
        raw[session.session_id] = session.model_dump()
        SESSIONS_FILE.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")


def delete_session(session_id: str) -> bool:
    _ensure_file()
    with _lock:
        raw = json.loads(SESSIONS_FILE.read_text(encoding="utf-8") or "{}")
        if session_id not in raw:
            return False
        del raw[session_id]
        SESSIONS_FILE.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
        return True

