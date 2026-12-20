"""Core data models (dataclasses with JSON-friendly conversion)."""
from __future__ import annotations
import time, uuid
from dataclasses import dataclass, field, asdict
from typing import Any

def _id(prefix="id"):
    return f"{prefix}_{uuid.uuid4().hex[:12]}"

@dataclass
class Entity:
    type: str
    value: str
    start: int = 0
    end: int = 0
    normalized: Any = None
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**d)

@dataclass
class IntentPrediction:
    intent: str
    confidence: float
    scores: dict = field(default_factory=dict)
    def to_dict(self): return asdict(self)

@dataclass
class Message:
    text: str
    role: str = "user"  # user | bot | system
    session_id: str = ""
    intent: str | None = None
    confidence: float = 0.0
    entities: list = field(default_factory=list)
    sentiment: str = "neutral"
    timestamp: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: _id("msg"))
    def to_dict(self):
        d = asdict(self)
        d["entities"] = [e.to_dict() if isinstance(e, Entity) else e for e in self.entities]
        return d
    @classmethod
    def from_dict(cls, d):
        d = dict(d); d["entities"] = [Entity.from_dict(e) if isinstance(e, dict) else e for e in d.get("entities", [])]
        return cls(**d)

@dataclass
class Turn:
    user_text: str
    bot_text: str
    intent: str = "fallback"
    confidence: float = 0.0
    state_before: str = "idle"
    state_after: str = "idle"
    entities: list = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)
    def to_dict(self):
        d = asdict(self)
        d["entities"] = [e.to_dict() if isinstance(e, Entity) else e for e in self.entities]
        return d

@dataclass
class Response:
    text: str
    session_id: str = ""
    intent: str = "fallback"
    confidence: float = 0.0
    state: str = "idle"
    entities: list = field(default_factory=list)
    sentiment: str = "neutral"
    suggestions: list = field(default_factory=list)
    slots: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    def to_dict(self):
        d = asdict(self)
        d["entities"] = [e.to_dict() if isinstance(e, Entity) else e for e in self.entities]
        return d

@dataclass
class IntentDefinition:
    name: str
    examples: list = field(default_factory=list)
    keywords: list = field(default_factory=list)
    responses: list = field(default_factory=list)
    required_slots: list = field(default_factory=list)  # list of slot names or dicts
    description: str = ""
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

@dataclass
class Session:
    id: str = field(default_factory=lambda: _id("sess"))
    user_id: str = "anonymous"
    state: str = "idle"
    context: dict = field(default_factory=dict)
    slots: dict = field(default_factory=dict)
    pending_slots: list = field(default_factory=list)
    pending_intent: str | None = None
    history: list = field(default_factory=list)  # list[Turn] or dicts
    fallback_count: int = 0
    turn_count: int = 0
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    active: bool = True
    def touch(self): self.updated_at = time.time()
    def to_dict(self):
        d = asdict(self)
        d["history"] = [h.to_dict() if isinstance(h, Turn) else h for h in self.history]
        return d
    @classmethod
    def from_dict(cls, d):
        d = dict(d)
        hist = []
        for h in d.get("history", []):
            if isinstance(h, dict):
                h = dict(h); h["entities"] = [Entity.from_dict(e) if isinstance(e, dict) else e for e in h.get("entities", [])]
                hist.append(Turn(**{k: v for k, v in h.items() if k in Turn.__dataclass_fields__}))
            else: hist.append(h)
        d["history"] = hist
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
