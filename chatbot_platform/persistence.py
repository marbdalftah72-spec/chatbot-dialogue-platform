"""Persistence: JSON files and SQLite session storage."""
from __future__ import annotations
import json, os, sqlite3
from .models import Session, IntentDefinition
from .errors import PersistenceError

def save_sessions_json(sessions, path: str) -> str:
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump([s.to_dict() for s in sessions], f, indent=2, ensure_ascii=False)
    except OSError as e: raise PersistenceError(str(e)) from e
    return path

def load_sessions_json(path: str) -> list[Session]:
    try:
        with open(path, encoding="utf-8") as f: data = json.load(f)
    except (OSError, json.JSONDecodeError) as e: raise PersistenceError(str(e)) from e
    return [Session.from_dict(d) for d in data]

def save_intents_json(definitions, path: str) -> str:
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"intents": [d.to_dict() for d in definitions]}, f, indent=2, ensure_ascii=False)
    except OSError as e: raise PersistenceError(str(e)) from e
    return path

def load_intents_json(path: str) -> list[IntentDefinition]:
    try:
        with open(path, encoding="utf-8") as f: data = json.load(f)
    except (OSError, json.JSONDecodeError) as e: raise PersistenceError(str(e)) from e
    items = data.get("intents", data) if isinstance(data, dict) else data
    return [IntentDefinition.from_dict(d) for d in items]

class SQLiteSessionStore:
    def __init__(self, path: str = ":memory:"):
        self.path = path
        self._conn = sqlite3.connect(path)
        self._conn.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, user_id TEXT, updated_at REAL, data TEXT)")
        self._conn.commit()
    def save(self, session: Session):
        self._conn.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?)",
                           (session.id, session.user_id, session.updated_at, json.dumps(session.to_dict())))
        self._conn.commit(); return session
    def load(self, session_id: str):
        row = self._conn.execute("SELECT data FROM sessions WHERE id=?", (session_id,)).fetchone()
        return Session.from_dict(json.loads(row[0])) if row else None
    def load_all(self) -> list[Session]:
        rows = self._conn.execute("SELECT data FROM sessions ORDER BY updated_at").fetchall()
        return [Session.from_dict(json.loads(r[0])) for r in rows]
    def delete(self, session_id: str) -> bool:
        cur = self._conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
        self._conn.commit(); return cur.rowcount > 0
    def count(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    def close(self): self._conn.close()
