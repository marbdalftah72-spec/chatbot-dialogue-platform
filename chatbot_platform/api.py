"""API-like facade: ChatbotAPI (embeddable, framework-free)."""
from __future__ import annotations
from .config import ChatbotConfig
from .dialogue import DialogueManager
from .intents import IntentClassifier, default_intents
from .models import IntentDefinition
from .session import SessionManager
from .validation import validate_message, validate_intent_definition, dataset_report
from .analytics import analyze_sessions, search_history
from .reporting import report_markdown, report_json, report_csv
from .training import evaluate, examples_from_definitions, train_and_evaluate
from .persistence import save_sessions_json, load_sessions_json, save_intents_json, load_intents_json

VERSION = "1.0.0"

class ChatbotAPI:
    """High-level interface.

    >>> api = ChatbotAPI()
    >>> api.chat("hello")["intent"]
    'greeting'
    """
    def __init__(self, config: ChatbotConfig | dict | None = None, definitions=None):
        self.config = config if isinstance(config, ChatbotConfig) else ChatbotConfig.from_dict(config or {})
        self.classifier = IntentClassifier().train(definitions or default_intents())
        self.sessions = SessionManager(self.config.session_ttl_seconds)
        self.dialogue = DialogueManager(self.classifier, self.config)

    # sessions -----------------------------------------------------------
    def create_session(self, user_id: str = "anonymous") -> dict:
        s = self.sessions.create(user_id)
        return {"session_id": s.id, "user_id": s.user_id, "state": s.state}
    def get_session(self, session_id: str) -> dict:
        return self.sessions.get(session_id).to_dict()
    def delete_session(self, session_id: str) -> bool:
        return self.sessions.delete(session_id)
    def list_sessions(self) -> list[dict]:
        return [{"session_id": s.id, "user_id": s.user_id, "state": s.state, "turns": s.turn_count}
                for s in self.sessions.list_sessions()]
    def reset_session(self, session_id: str) -> dict:
        s = self.sessions.get(session_id)
        s.state, s.slots, s.pending_slots, s.pending_intent = "idle", {}, [], None
        s.context, s.history, s.fallback_count, s.turn_count = {}, [], 0, 0
        return {"session_id": s.id, "state": s.state}

    # chat ---------------------------------------------------------------
    def chat(self, text: str, session_id: str | None = None, user_id: str = "anonymous") -> dict:
        validate_message(text, self.config.max_message_length)
        session = self.sessions.get_or_create(session_id, user_id)
        return self.dialogue.process(session, text).to_dict()
    def analyze(self, text: str) -> dict:
        """NLU only, without touching dialogue state."""
        return self.dialogue.pipeline.process(text).to_dict()

    # intents ------------------------------------------------------------
    def list_intents(self) -> list[dict]:
        return [self.classifier.definitions[n].to_dict() for n in self.classifier.list_intents()]
    def add_intent(self, definition) -> dict:
        d = definition if isinstance(definition, IntentDefinition) else IntentDefinition.from_dict(definition)
        validate_intent_definition(d)
        self.classifier.add_intent(d); self.classifier.train()
        return d.to_dict()
    def remove_intent(self, name: str) -> bool:
        self.classifier.remove_intent(name); self.classifier.train(); return True

    # stats / reports / evaluation ---------------------------------------
    def stats(self) -> dict:
        return analyze_sessions(self.sessions.list_sessions())
    def report(self, format: str = "markdown") -> str:
        sessions = self.sessions.list_sessions()
        dataset = dataset_report(list(self.classifier.definitions.values()))
        if format == "json": return report_json(sessions, dataset)
        if format == "csv": return report_csv(sessions)
        return report_markdown(sessions, dataset)
    def evaluate(self) -> dict:
        return evaluate(self.classifier, examples_from_definitions(list(self.classifier.definitions.values())))
    def holdout_evaluation(self) -> dict:
        return train_and_evaluate(list(self.classifier.definitions.values()))
    def dataset_report(self) -> dict:
        return dataset_report(list(self.classifier.definitions.values()))
    def search(self, keyword: str) -> list[dict]:
        return search_history(self.sessions.list_sessions(), keyword)
    def health(self) -> dict:
        return {"status": "ok", "version": VERSION, "bot_name": self.config.bot_name,
                "intents": len(self.classifier.definitions), "sessions": self.sessions.count(),
                "trained": self.classifier.trained}

    # persistence ----------------------------------------------------------
    def export_sessions(self, path: str) -> str:
        return save_sessions_json(self.sessions.list_sessions(), path)
    def import_sessions(self, path: str) -> int:
        loaded = load_sessions_json(path)
        for s in loaded: self.sessions.add(s)
        return len(loaded)
    def export_intents(self, path: str) -> str:
        return save_intents_json(list(self.classifier.definitions.values()), path)
    def import_intents(self, path: str) -> int:
        defs = load_intents_json(path)
        for d in defs: validate_intent_definition(d); self.classifier.add_intent(d)
        self.classifier.train()
        return len(defs)
