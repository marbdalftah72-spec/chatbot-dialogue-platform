"""In-memory session management with expiry."""
from __future__ import annotations
import time
from .models import Session
from .errors import SessionNotFoundError

class SessionManager:
    def __init__(self, ttl_seconds: int = 3600):
        self.ttl = ttl_seconds
        self._sessions: dict[str, Session] = {}
    def create(self, user_id: str = "anonymous") -> Session:
        s = Session(user_id=user_id)
        self._sessions[s.id] = s
        return s
    def get(self, session_id: str) -> Session:
        s = self._sessions.get(session_id)
        if s is None: raise SessionNotFoundError(session_id)
        return s
    def get_or_create(self, session_id: str | None = None, user_id: str = "anonymous") -> Session:
        if session_id and session_id in self._sessions:
            return self._sessions[session_id]
        s = self.create(user_id)
        if session_id:
            # honour caller-supplied id
            del self._sessions[s.id]; s.id = session_id; self._sessions[s.id] = s
        return s
    def delete(self, session_id: str) -> bool:
        return self._sessions.pop(session_id, None) is not None
    def list_sessions(self) -> list[Session]:
        return list(self._sessions.values())
    def count(self) -> int: return len(self._sessions)
    def add(self, session: Session): self._sessions[session.id] = session; return session
    def prune_expired(self, now: float | None = None) -> int:
        now = now or time.time()
        expired = [sid for sid, s in self._sessions.items() if now - s.updated_at > self.ttl]
        for sid in expired: del self._sessions[sid]
        return len(expired)
    def clear(self): self._sessions.clear()
