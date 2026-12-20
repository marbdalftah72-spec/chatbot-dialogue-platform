"""Fallback handling with escalation and suggestions."""
from __future__ import annotations

_MESSAGES = [
    "I am not sure I understood that. Could you rephrase?",
    "Sorry, I still did not get that. Try asking for help to see what I can do.",
    "I am having trouble with that request. Here are some things I can do:",
]
DEFAULT_SUGGESTIONS = ["help", "tell me a joke", "calculate 12 * 8", "my name is Ada"]

class FallbackHandler:
    def __init__(self, escalation_after: int = 2):
        self.escalation_after = escalation_after
    def message_for(self, fallback_count: int) -> str:
        idx = min(max(fallback_count - 1, 0), len(_MESSAGES) - 1)
        return _MESSAGES[idx]
    def suggestions_for(self, fallback_count: int, intent_names=None) -> list[str]:
        if fallback_count >= self.escalation_after:
            return list(DEFAULT_SUGGESTIONS)
        return ["help"]
    def should_escalate(self, fallback_count: int) -> bool:
        return fallback_count >= self.escalation_after + 1
