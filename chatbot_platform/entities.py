"""Regex entity extraction: email, url, date, time, number, money, percent, mention, hashtag, quoted."""
from __future__ import annotations
import re
from .models import Entity

_PATTERNS = [
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("url", re.compile(r"https?://[^\s]+|www\.[^\s]+")),
    ("date", re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b")),
    ("time", re.compile(r"\b\d{1,2}:\d{2}(?:\s*[ap]m)?\b", re.I)),
    ("money", re.compile(r"[$€£]\s?\d+(?:\.\d{1,2})?|\b\d+(?:\.\d{1,2})?\s?(?:dollars|usd|eur|euros|pounds)\b", re.I)),
    ("percent", re.compile(r"\b\d+(?:\.\d+)?\s?%")),
    ("hashtag", re.compile(r"#\w+")),
    ("mention", re.compile(r"@\w+")),
    ("quoted", re.compile(r'"([^"]+)"')),
    ("number", re.compile(r"\b-?\d+(?:\.\d+)?\b")),
]

def _normalize_value(kind, value):
    if kind == "number":
        try: return float(value) if "." in value else int(value)
        except ValueError: return value
    if kind == "percent":
        try: return float(value.rstrip("% ").strip())
        except ValueError: return value
    if kind == "money":
        m = re.search(r"\d+(?:\.\d+)?", value)
        return float(m.group()) if m else value
    if kind == "email": return value.lower()
    return value

def extract_entities(text: str) -> list[Entity]:
    text = text or ""
    found, occupied = [], []
    for kind, pat in _PATTERNS:
        for m in pat.finditer(text):
            s, e = m.span()
            # skip numbers already inside a larger entity (date/time/money/percent)
            if any(s >= os and e <= oe for os, oe in occupied):
                continue
            value = m.group(1) if kind == "quoted" and m.groups() else m.group()
            found.append(Entity(type=kind, value=value, start=s, end=e, normalized=_normalize_value(kind, value)))
            occupied.append((s, e))
    return sorted(found, key=lambda x: x.start)

def entities_by_type(entities) -> dict:
    out = {}
    for e in entities: out.setdefault(e.type, []).append(e)
    return out

def first_entity(entities, kind):
    for e in entities:
        if e.type == kind: return e
    return None

def extract_name(text: str):
    """Extract a self-introduced name: 'my name is X' / 'i am X' / 'call me X'."""
    m = re.search(r"(?:my name is|call me|i am|i'm)\s+([A-Za-z][A-Za-z\-']+(?:\s+[A-Za-z][A-Za-z\-']+)?)", text or "", re.I)
    if not m: return None
    name = m.group(1).strip()
    # trim trailing filler words
    name = re.split(r"\s+(?:and|from|here|today)\b", name, flags=re.I)[0]
    if name.lower() in {"happy","sad","fine","good","here","sorry","looking","trying","not","a","an","the"}:
        return None
    return name.title()
