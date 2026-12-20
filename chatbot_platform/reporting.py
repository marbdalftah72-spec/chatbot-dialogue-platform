"""Human- and machine-readable reports (Markdown / JSON / CSV)."""
from __future__ import annotations
import csv, io, json
from .analytics import analyze_sessions

def report_dict(sessions, dataset=None) -> dict:
    r = {"analytics": analyze_sessions(sessions)}
    if dataset is not None: r["dataset"] = dataset
    return r

def report_json(sessions, dataset=None, indent=2) -> str:
    return json.dumps(report_dict(sessions, dataset), indent=indent, ensure_ascii=False)

def report_markdown(sessions, dataset=None) -> str:
    a = analyze_sessions(sessions)
    lines = ["# Chatbot Dialogue Report", "",
             f"- Sessions: **{a['sessions']}**",
             f"- Turns: **{a['turns']}**",
             f"- Average turns / session: **{a['avg_turns_per_session']}**",
             f"- Fallback rate: **{a['fallback_rate']:.1%}** ({a['fallback_count']} fallbacks)",
             f"- Average confidence: **{a['avg_confidence']:.3f}**",
             f"- Top intent: **{a['top_intent']}**", "",
             "## Intent counts", "", "| Intent | Count |", "| --- | ---: |"]
    for name, count in a["intent_counts"].items():
        lines.append(f"| {name} | {count} |")
    lines += ["", "## Entity counts", "", "| Entity | Count |", "| --- | ---: |"]
    for name, count in a["entity_counts"].items():
        lines.append(f"| {name} | {count} |")
    if dataset is not None:
        lines += ["", "## Dataset", "",
                  f"- Intents: **{dataset.get('intents')}**, examples: **{dataset.get('examples')}**, valid: **{dataset.get('valid')}**"]
        for err in dataset.get("errors", []):
            lines.append(f"- Error: {err}")
    return "\n".join(lines) + "\n"

def report_csv(sessions) -> str:
    a = analyze_sessions(sessions)
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["intent", "count"])
    for name, count in a["intent_counts"].items(): w.writerow([name, count])
    return buf.getvalue()
