from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterable, List


DB_PATH = os.environ.get("DTA_DB_PATH", os.path.join(os.getcwd(), "dta_host.sqlite"))


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                t REAL,
                type TEXT,
                metrics TEXT,
                perception TEXT,
                evidence TEXT,
                rule_query TEXT
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                started_at REAL,
                ended_at REAL
            )
            """
        )
        con.commit()


def insert_event(ev: Dict[str, Any]) -> None:
    import json

    with sqlite3.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute(
            "INSERT OR IGNORE INTO sessions(session_id, started_at, ended_at) VALUES (?, ?, ?)",
            (ev["session_id"], ev.get("t", 0.0), None),
        )
        cur.execute(
            """
            INSERT INTO events(session_id, t, type, metrics, perception, evidence, rule_query)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ev["session_id"],
                ev.get("t", 0.0),
                ev.get("type", ""),
                json.dumps(ev.get("metrics", {})),
                json.dumps(ev.get("perception", {})),
                json.dumps(ev.get("evidence", {})),
                ev.get("rule_query", ""),
            ),
        )
        con.commit()


def list_sessions() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        for r in cur.execute("SELECT session_id, started_at, ended_at FROM sessions ORDER BY started_at DESC"):
            rows.append(dict(r))
    return rows


def list_events(session_id: str) -> List[Dict[str, Any]]:
    import json

    rows: List[Dict[str, Any]] = []
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        for r in cur.execute(
            "SELECT t, type, metrics, perception, evidence, rule_query FROM events WHERE session_id=? ORDER BY t ASC",
            (session_id,),
        ):
            d = dict(r)
            for k in ("metrics", "perception", "evidence"):
                try:
                    d[k] = json.loads(d[k]) if d[k] else {}
                except Exception:
                    d[k] = {}
            rows.append(d)
    return rows

