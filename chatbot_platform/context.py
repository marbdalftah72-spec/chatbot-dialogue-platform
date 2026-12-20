"""Conversation context variables with turn-based expiry."""
from __future__ import annotations

class ContextStore:
    """Wraps a plain dict so it can live inside a Session and serialize."""
    def __init__(self, data: dict | None = None):
        self._data = data if data is not None else {}
        self._data.setdefault("_ttl", {})
    @property
    def raw(self): return self._data
    def set(self, key, value, ttl_turns: int | None = None):
        self._data[key] = value
        if ttl_turns is not None: self._data["_ttl"][key] = ttl_turns
        elif key in self._data["_ttl"]: del self._data["_ttl"][key]
    def get(self, key, default=None): return self._data.get(key, default)
    def has(self, key): return key in self._data and not key.startswith("_")
    def delete(self, key):
        self._data.pop(key, None); self._data["_ttl"].pop(key, None)
    def clear(self): self._data.clear(); self._data["_ttl"] = {}
    def keys(self): return [k for k in self._data if not k.startswith("_")]
    def snapshot(self): return {k: v for k, v in self._data.items() if not k.startswith("_")}
    def tick(self):
        """Advance one turn; expire TTL variables. Returns expired keys."""
        expired = []
        for key in list(self._data["_ttl"]):
            self._data["_ttl"][key] -= 1
            if self._data["_ttl"][key] <= 0:
                expired.append(key); self.delete(key)
        return expired
