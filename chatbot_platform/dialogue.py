"""Dialogue manager: state machine, slot filling, confirmation, fallback."""
from __future__ import annotations
import datetime
from .config import ChatbotConfig
from .context import ContextStore
from .models import Response, Session, Turn
from .pipeline import NLUPipeline
from .policy import default_policy
from .fallback import FallbackHandler
from .templates import TemplateEngine
from .slots import SlotFiller, get_slot_definition, validate_slot_value
from .calculator import calculate_from_text
from .entities import extract_name
from .errors import SlotValidationError
from .normalizer import normalize_for_matching

STATES = ("idle", "collecting_slots", "confirming", "completed")

class DialogueManager:
    def __init__(self, classifier, config: ChatbotConfig | None = None, policy=None):
        self.classifier = classifier
        self.config = (config or ChatbotConfig()).validate()
        self.pipeline = NLUPipeline(classifier)
        self.policy = policy or default_policy()
        self.fallback = FallbackHandler(self.config.fallback_escalation_after)
        self.templates = TemplateEngine()

    # -- helpers ---------------------------------------------------------
    def _variables(self, session: Session, extra=None) -> dict:
        ctx = ContextStore(session.context)
        now = datetime.datetime.now()
        v = {"name": ctx.get("name") or session.slots.get("name"),
             "time": now.strftime("%H:%M"), "date": now.strftime("%Y-%m-%d (%A)"),
             "bot_name": self.config.bot_name}
        v["name_part"] = f", {v['name']}" if v["name"] else ""
        v.update(session.slots)
        if extra: v.update(extra)
        return {k: val for k, val in v.items() if val is not None}

    def _finish(self, session, user_text, bot_text, intent, confidence, state_before, result, suggestions=None, metadata=None):
        session.state = session.state if session.state in STATES else "idle"
        turn = Turn(user_text=user_text, bot_text=bot_text, intent=intent, confidence=confidence,
                    state_before=state_before, state_after=session.state,
                    entities=result.entities if result else [])
        session.history.append(turn)
        if len(session.history) > self.config.max_history:
            session.history = session.history[-self.config.max_history:]
        session.turn_count += 1
        session.touch()
        ContextStore(session.context).tick()
        return Response(text=bot_text, session_id=session.id, intent=intent, confidence=confidence,
                        state=session.state, entities=result.entities if result else [],
                        sentiment=result.sentiment if result else "neutral",
                        suggestions=suggestions or [], slots=dict(session.slots),
                        metadata=metadata or {})

    def _respond_intent(self, session, definition, user_text, result, state_before, extra_vars=None):
        variables = self._variables(session, extra_vars)
        # ask_name special-case when name unknown
        if definition.name == "ask_name" and not variables.get("name"):
            text = "You have not told me your name yet. What should I call you?"
            session.state = "collecting_slots"; session.pending_intent = "name_introduction"
            session.pending_slots = ["name"]
            return self._finish(session, user_text, text, definition.name, result.confidence, state_before, result)
        text = self.templates.choose(definition.name, definition.responses, variables)
        session.state = "idle"; session.pending_intent = None; session.pending_slots = []
        return self._finish(session, user_text, text, definition.name, result.confidence, state_before, result)

    # -- main entry ------------------------------------------------------
    def process(self, session: Session, text: str) -> Response:
        text = "" if text is None else str(text)
        state_before = session.state
        result = self.pipeline.process(text)
        normalized = normalize_for_matching(text)

        # 1) policy rules (empty / cancel)
        rule = self.policy.evaluate(text, session, result)
        if rule is not None:
            if rule.action == "cancel":
                session.state = "idle"; session.pending_slots = []; session.pending_intent = None
            return self._finish(session, text, rule.response, "cancel" if rule.action == "cancel" else "fallback",
                                1.0, state_before, result)

        # 2) slot-filling continuation
        if session.state == "collecting_slots" and session.pending_slots:
            if normalized in {"cancel","stop","never mind","forget it"}:
                session.state = "idle"; session.pending_slots = []; session.pending_intent = None
                return self._finish(session, text, "Okay, cancelled.", "cancel", 1.0, state_before, result)
            pending_entry = session.pending_slots[0]
            slot_name = pending_entry["name"] if isinstance(pending_entry, dict) else pending_entry
            definition = get_slot_definition(pending_entry)
            try:
                value = validate_slot_value(definition, text)
            except SlotValidationError as e:
                return self._finish(session, text, f"Sorry, {e}. {definition.prompt}",
                                    session.pending_intent or "fallback", result.confidence, state_before, result)
            session.slots[slot_name] = value
            if slot_name == "name":
                ContextStore(session.context).set("name", value)
            session.pending_slots = session.pending_slots[1:]
            if session.pending_slots:
                nxt = get_slot_definition(session.pending_slots[0])
                return self._finish(session, text, nxt.prompt, session.pending_intent or "fallback",
                                    result.confidence, state_before, result)
            intent_name = session.pending_intent or "fallback"
            session.state = "idle"; session.pending_intent = None
            session.fallback_count = 0
            if intent_name in self.classifier.definitions:
                return self._respond_intent(session, self.classifier.definitions[intent_name], text, result, state_before)
            return self._finish(session, text, "Got it, thanks!", intent_name, result.confidence, state_before, result)

        # 3) calculation shortcut (strong signal)
        calc = None
        try: calc = calculate_from_text(text)
        except Exception: calc = None
        if calc is not None and any(w in normalized for w in ("calculate","compute","what is","plus","times","divided","minus")) or (calc is not None and any(c in text for c in "+*/")):
            session.fallback_count = 0
            return self._finish(session, text, f"The result is {calc}.", "calculate", max(result.confidence, 0.9),
                                state_before, result, metadata={"result": calc})

        # 4) name introduction shortcut
        name = extract_name(text)
        if name and ("my name is" in normalized or "call me" in normalized):
            session.slots["name"] = name
            ContextStore(session.context).set("name", name)
            session.fallback_count = 0
            return self._finish(session, text, f"Nice to meet you, {name}! I will remember that.",
                                "name_introduction", max(result.confidence, 0.9), state_before, result)

        # 5) intent classification + confidence gate
        if result.confidence < self.config.confidence_threshold:
            session.fallback_count += 1
            msg = self.fallback.message_for(session.fallback_count)
            sugg = self.fallback.suggestions_for(session.fallback_count, self.classifier.list_intents())
            return self._finish(session, text, msg, "fallback", result.confidence, state_before, result,
                                suggestions=sugg, metadata={"fallback_count": session.fallback_count,
                                                             "escalate": self.fallback.should_escalate(session.fallback_count)})
        definition = self.classifier.definitions[result.intent]
        session.fallback_count = 0

        # 6) slot requirements
        if definition.required_slots:
            filler = SlotFiller(definition.required_slots)
            filler.fill_from_text(text)
            for k, v in filler.values.items():
                session.slots[k] = v
                if k == "name": ContextStore(session.context).set("name", v)
            pending_names = {d.name for d in filler.pending}
            pending = [entry for entry in definition.required_slots
                       if (entry["name"] if isinstance(entry, dict) else entry) in pending_names]
            if pending:
                session.state = "collecting_slots"
                session.pending_intent = definition.name
                session.pending_slots = pending
                prompt = get_slot_definition(pending[0]).prompt
                return self._finish(session, text, prompt, definition.name, result.confidence, state_before, result)
        return self._respond_intent(session, definition, text, result, state_before)
