"""Conversation analytics over sessions."""
from __future__ import annotations
from collections import Counter

def _turns(sessions):
    for s in sessions:
        for h in s.history:
            yield h if isinstance(h, dict) else h.to_dict()

def analyze_sessions(sessions) -> dict:
    sessions = list(sessions)
    turns = list(_turns(sessions))
    intents = Counter(t.get("intent", "fallback") for t in turns)
    entities = Counter()
    for t in turns:
        for e in t.get("entities", []):
            entities[e.get("type", "unknown") if isinstance(e, dict) else e.type] += 1
    total = len(turns)
    fallbacks = intents.get("fallback", 0)
    confidences = [t.get("confidence", 0.0) for t in turns]
    return {
        "sessions": len(sessions),
        "turns": total,
        "avg_turns_per_session": round(total / len(sessions), 3) if sessions else 0.0,
        "intent_counts": dict(intents.most_common()),
        "top_intent": intents.most_common(1)[0][0] if intents else None,
        "fallback_count": fallbacks,
        "fallback_rate": round(fallbacks / total, 4) if total else 0.0,
        "avg_confidence": round(sum(confidences) / len(confidences), 4) if confidences else 0.0,
        "entity_counts": dict(entities.most_common()),
        "active_sessions": sum(1 for s in sessions if getattr(s, "active", True)),
    }

def intent_distribution(sessions) -> dict:
    stats = analyze_sessions(sessions)
    total = stats["turns"] or 1
    return {k: round(v / total, 4) for k, v in stats["intent_counts"].items()}

def search_history(sessions, keyword: str) -> list[dict]:
    kw = (keyword or "").lower()
    hits = []
    for s in sessions:
        for h in s.history:
            d = h if isinstance(h, dict) else h.to_dict()
            if kw in d.get("user_text", "").lower() or kw in d.get("bot_text", "").lower():
                hits.append({"session_id": s.id, **d})
    return hits
