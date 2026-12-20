"""Command-line interface.

Usage:
    python -m chatbot_platform chat "hello"
    python -m chatbot_platform demo
    python -m chatbot_platform intents
    python -m chatbot_platform analyze "my name is Ada"
    python -m chatbot_platform evaluate
    python -m chatbot_platform validate
    python -m chatbot_platform report --format markdown
    python -m chatbot_platform interactive
"""
from __future__ import annotations
import argparse, json, sys
from .api import ChatbotAPI, VERSION

DEMO_SCRIPT = ["hello", "my name is Ada", "what is my name", "calculate 12 * 8",
               "tell me a joke", "remind me to water the plants", "thank you", "bye"]

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="chatbot-platform", description="Chatbot Dialogue Platform CLI")
    p.add_argument("--version", action="version", version=f"chatbot-platform {VERSION}")
    sub = p.add_subparsers(dest="command")
    c = sub.add_parser("chat", help="send one message"); c.add_argument("message", nargs="+")
    c.add_argument("--session", default=None); c.add_argument("--json", action="store_true")
    sub.add_parser("demo", help="run a scripted demo conversation")
    sub.add_parser("interactive", help="interactive REPL (Ctrl-D / 'quit' to exit)")
    sub.add_parser("intents", help="list intents")
    a = sub.add_parser("analyze", help="NLU analysis of a message"); a.add_argument("message", nargs="+")
    sub.add_parser("evaluate", help="evaluate classifier on its examples")
    sub.add_parser("validate", help="validate the intent dataset")
    r = sub.add_parser("report", help="conversation report")
    r.add_argument("--format", choices=["markdown", "json", "csv"], default="markdown")
    s = sub.add_parser("stats", help="stats after the demo script")
    return p

def _demo(api: ChatbotAPI, out) -> str:
    session = api.create_session()["session_id"]
    for line in DEMO_SCRIPT:
        resp = api.chat(line, session)
        print(f"You: {line}", file=out)
        print(f"Bot [{resp['intent']} {resp['confidence']:.2f}]: {resp['text']}", file=out)
    return session

def main(argv=None, out=None) -> int:
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    api = ChatbotAPI()
    cmd = args.command or "demo"
    if cmd == "chat":
        resp = api.chat(" ".join(args.message), args.session)
        print(json.dumps(resp, indent=2, ensure_ascii=False) if args.json else resp["text"], file=out)
    elif cmd == "demo":
        _demo(api, out)
    elif cmd == "interactive":
        session = api.create_session()["session_id"]
        print("Type a message ('quit' to exit).", file=out)
        while True:
            try: line = input("You: ")
            except EOFError: break
            if line.strip().lower() in {"quit", "exit"}: break
            print(f"Bot: {api.chat(line, session)['text']}", file=out)
    elif cmd == "intents":
        for d in api.list_intents():
            print(f"{d['name']}: {len(d['examples'])} examples — {d['description']}", file=out)
    elif cmd == "analyze":
        print(json.dumps(api.analyze(" ".join(args.message)), indent=2, ensure_ascii=False), file=out)
    elif cmd == "evaluate":
        result = api.evaluate(); holdout = api.holdout_evaluation()
        print(f"Training accuracy: {result['accuracy']:.1%} ({result['correct']}/{result['total']})", file=out)
        print(f"Hold-out accuracy: {holdout['accuracy']:.1%} ({holdout['correct']}/{holdout['total']})", file=out)
    elif cmd == "validate":
        report = api.dataset_report()
        print(json.dumps(report, indent=2, ensure_ascii=False), file=out)
        return 0 if report["valid"] else 1
    elif cmd == "report":
        _demo(api, _NullOut())
        print(api.report(args.format), file=out)
    elif cmd == "stats":
        _demo(api, _NullOut())
        print(json.dumps(api.stats(), indent=2, ensure_ascii=False), file=out)
    return 0

class _NullOut:
    def write(self, *a, **k): pass
    def flush(self): pass

if __name__ == "__main__":
    raise SystemExit(main())
