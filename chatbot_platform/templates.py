"""Response templates with variant rotation."""
from __future__ import annotations
import re
from .errors import TemplateError

_PLACEHOLDER = re.compile(r"\{(\w+)\}")

def placeholders(template: str) -> list[str]:
    return _PLACEHOLDER.findall(template or "")

def render_template(template: str, variables: dict | None = None, *, strict=False) -> str:
    variables = variables or {}
    def repl(m):
        key = m.group(1)
        if key in variables and variables[key] is not None:
            return str(variables[key])
        if strict: raise TemplateError(f"missing template variable: {key}")
        return ""
    out = _PLACEHOLDER.sub(repl, template or "")
    out = re.sub(r"\s+([,.!?])", r"\1", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out

class TemplateEngine:
    def __init__(self):
        self._counters: dict[str, int] = {}
    def choose(self, key: str, variants: list[str], variables: dict | None = None) -> str:
        if not variants: return ""
        # prefer variants whose placeholders are all satisfiable
        variables = variables or {}
        usable = [v for v in variants if all(p in variables and variables[p] is not None for p in placeholders(v))] or variants
        idx = self._counters.get(key, 0)
        self._counters[key] = idx + 1
        return render_template(usable[idx % len(usable)], variables)
    def reset(self): self._counters.clear()
