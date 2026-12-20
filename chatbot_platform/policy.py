"""Rule-based dialogue policy evaluated before intent handling."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable

@dataclass
class PolicyRule:
    name: str
    condition: Callable  # (text, session, prediction) -> bool
    action: str          # respond | cancel | escalate | confirm
    response: str = ""
    priority: int = 0
    def matches(self, text, session, prediction) -> bool:
        try: return bool(self.condition(text, session, prediction))
        except Exception: return False

class PolicyEngine:
    def __init__(self, rules=None):
        self.rules: list[PolicyRule] = list(rules or [])
    def add_rule(self, rule: PolicyRule):
        self.rules.append(rule); return rule
    def evaluate(self, text, session, prediction):
        for rule in sorted(self.rules, key=lambda r: -r.priority):
            if rule.matches(text, session, prediction):
                return rule
        return None

def default_policy() -> PolicyEngine:
    from .normalizer import normalize_for_matching
    def is_cancel(text, session, pred):
        return normalize_for_matching(text) in {"cancel","stop","forget it","never mind","abort"} and session.state != "idle"
    def is_empty(text, session, pred):
        return not (text or "").strip()
    return PolicyEngine([
        PolicyRule("empty_message", is_empty, "respond", "Please type a message.", priority=100),
        PolicyRule("cancel_flow", is_cancel, "cancel", "Okay, cancelled.", priority=90),
    ])
