"""Persistencia en SQLite: sesiones, pesos de la comunidad, clics y alertas de precio."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, created TEXT, state TEXT);
CREATE TABLE IF NOT EXISTS global_weights (category TEXT PRIMARY KEY, weights TEXT, picks INTEGER);
CREATE TABLE IF NOT EXISTS clicks (id INTEGER PRIMARY KEY AUTOINCREMENT, offer_id TEXT, session_id TEXT, dest TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS alerts (id TEXT PRIMARY KEY, offer_id TEXT, target REAL, contact TEXT, at TEXT);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: str | None = None):
        self.path = path or os.environ.get("PULSO_DB", "pulso.db")
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.executescript(SCHEMA)

    def _exec(self, sql: str, args: tuple = ()):
        with self._lock:
            cur = self._conn.execute(sql, args)
            self._conn.commit()
            return cur

    # Sesiones
    def create_session(self, state: dict) -> str:
        sid = uuid.uuid4().hex[:12]
        self._exec("INSERT INTO sessions VALUES (?,?,?)", (sid, _now(), json.dumps(state)))
        return sid

    def get_session(self, sid: str) -> dict | None:
        row = self._exec("SELECT state FROM sessions WHERE id=?", (sid,)).fetchone()
        return json.loads(row[0]) if row else None

    def save_session(self, sid: str, state: dict) -> None:
        self._exec("UPDATE sessions SET state=? WHERE id=?", (json.dumps(state), sid))

    # Aprendizaje colectivo
    def global_weights(self, category: str) -> dict | None:
        row = self._exec("SELECT weights FROM global_weights WHERE category=?", (category,)).fetchone()
        return json.loads(row[0]) if row else None

    def save_global_weights(self, category: str, weights: dict) -> None:
        self._exec(
            "INSERT INTO global_weights VALUES (?,?,1) ON CONFLICT(category) DO UPDATE SET weights=excluded.weights, picks=picks+1",
            (category, json.dumps(weights)))

    # Clics y alertas
    def log_click(self, offer_id: str, session_id: str | None, dest: str) -> None:
        self._exec("INSERT INTO clicks (offer_id, session_id, dest, at) VALUES (?,?,?,?)", (offer_id, session_id, dest, _now()))

    def add_alert(self, offer_id: str, target: float, contact: str | None) -> str:
        aid = uuid.uuid4().hex[:10]
        self._exec("INSERT INTO alerts VALUES (?,?,?,?,?)", (aid, offer_id, target, contact, _now()))
        return aid

    def stats(self) -> dict:
        q = lambda sql: self._exec(sql).fetchone()[0]   # noqa: E731
        return {"sessions": q("SELECT COUNT(*) FROM sessions"), "clicks": q("SELECT COUNT(*) FROM clicks"),
                "alerts": q("SELECT COUNT(*) FROM alerts"),
                "community_picks": q("SELECT COALESCE(SUM(picks),0) FROM global_weights")}
