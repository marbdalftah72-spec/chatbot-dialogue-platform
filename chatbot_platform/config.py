"""Chatbot configuration."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from .errors import ValidationError

@dataclass
class ChatbotConfig:
    bot_name: str = "Dialogue Assistant"
    confidence_threshold: float = 0.25
    max_message_length: int = 2000
    max_history: int = 200
    session_ttl_seconds: int = 3600
    fallback_escalation_after: int = 2
    language: str = "en"
    def validate(self):
        if not self.bot_name.strip(): raise ValidationError("bot_name must not be empty")
        if not 0.0 <= self.confidence_threshold <= 1.0: raise ValidationError("confidence_threshold must be in [0,1]")
        if self.max_message_length < 1: raise ValidationError("max_message_length must be positive")
        if self.max_history < 1: raise ValidationError("max_history must be positive")
        if self.session_ttl_seconds < 1: raise ValidationError("session_ttl_seconds must be positive")
        if self.fallback_escalation_after < 1: raise ValidationError("fallback_escalation_after must be positive")
        return self
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d):
        cfg = cls(**{k: v for k, v in (d or {}).items() if k in cls.__dataclass_fields__})
        return cfg.validate()
