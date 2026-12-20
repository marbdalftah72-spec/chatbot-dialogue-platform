import unittest
from chatbot_platform import ChatbotAPI
from chatbot_platform.context import ContextStore
from chatbot_platform.templates import render_template, TemplateEngine, placeholders
from chatbot_platform.slots import SlotFiller, validate_slot_value, get_slot_definition
from chatbot_platform.fallback import FallbackHandler
from chatbot_platform.policy import PolicyEngine, PolicyRule, default_policy
from chatbot_platform.errors import SlotValidationError
from chatbot_platform.session import SessionManager
from chatbot_platform.errors import SessionNotFoundError

class TestDialogue(unittest.TestCase):
    def setUp(self):
        self.api = ChatbotAPI(); self.sid = self.api.create_session()["session_id"]
    def chat(self, m): return self.api.chat(m, self.sid)
    def test_greeting(self): self.assertEqual(self.chat("hello")["intent"], "greeting")
    def test_name_memory(self):
        self.chat("my name is Ada Lovelace")
        r = self.chat("what is my name")
        self.assertIn("Ada Lovelace", r["text"])
    def test_ask_name_unknown_prompts(self):
        r = self.chat("what is my name")
        self.assertEqual(r["state"], "collecting_slots")
        r2 = self.chat("Grace Hopper")
        self.assertIn("Grace Hopper", r2["text"])
    def test_calculation(self):
        r = self.chat("calculate 12 * 8"); self.assertIn("96", r["text"]); self.assertEqual(r["intent"], "calculate")
    def test_reminder_slot_flow(self):
        r = self.chat("remind me"); self.assertEqual(r["state"], "collecting_slots")
        r2 = self.chat("water the plants")
        self.assertIn("water the plants", r2["text"]); self.assertEqual(r2["state"], "idle")
    def test_reminder_inline(self):
        r = self.chat("remind me to call the library"); self.assertIn("call the library", r["text"])
    def test_cancel_slot_flow(self):
        self.chat("remind me"); r = self.chat("cancel")
        self.assertEqual(r["state"], "idle"); self.assertIn("cancelled", r["text"].lower())
    def test_fallback_escalation(self):
        r1 = self.chat("zxqw blorp fnord"); r2 = self.chat("zxqw blorp"); r3 = self.chat("zxqw")
        self.assertEqual(r1["intent"], "fallback")
        self.assertTrue(len(r3["suggestions"]) >= len(r1["suggestions"]))
    def test_fallback_resets_after_success(self):
        self.chat("zxqw blorp"); self.chat("hello")
        r = self.chat("zxqw blorp"); self.assertEqual(r["metadata"]["fallback_count"], 1)
    def test_empty_message(self): self.assertIn("type a message", self.chat("")["text"].lower())
    def test_help_and_joke_and_bye(self):
        self.assertEqual(self.chat("help")["intent"], "help")
        self.assertEqual(self.chat("tell me a joke")["intent"], "joke")
        self.assertEqual(self.chat("bye")["intent"], "goodbye")
    def test_history_recorded(self):
        self.chat("hello"); self.chat("bye")
        self.assertEqual(len(self.api.get_session(self.sid)["history"]), 2)
    def test_sessions_isolated(self):
        other = self.api.create_session()["session_id"]
        self.chat("my name is Ada")
        r = self.api.chat("what is my name", other)
        self.assertNotIn("Ada", r["text"])
    def test_reset_session(self):
        self.chat("my name is Ada"); self.api.reset_session(self.sid)
        self.assertNotIn("Ada", self.chat("what is my name")["text"])

class TestContextTemplatesSlots(unittest.TestCase):
    def test_context_ttl(self):
        c = ContextStore(); c.set("topic", "ai", ttl_turns=2)
        c.tick(); self.assertTrue(c.has("topic"))
        c.tick(); self.assertFalse(c.has("topic"))
    def test_template_render(self):
        self.assertEqual(render_template("Hi {name}!", {"name": "Ada"}), "Hi Ada!")
        self.assertEqual(render_template("Hi {name}!", {}), "Hi!")
        self.assertEqual(placeholders("Hi {name}, {x}"), ["name", "x"])
    def test_template_rotation_and_usable(self):
        e = TemplateEngine()
        self.assertEqual(e.choose("k", ["a {name}", "b"], {}), "b")
        self.assertIn(e.choose("k2", ["one", "two"], {}), {"one", "two"})
    def test_slot_validation(self):
        self.assertEqual(validate_slot_value(get_slot_definition("amount"), "42"), 42)
        self.assertEqual(validate_slot_value(get_slot_definition("email"), "ada@example.com"), "ada@example.com")
        with self.assertRaises(SlotValidationError):
            validate_slot_value(get_slot_definition("email"), "not-an-email")
    def test_slot_filler(self):
        f = SlotFiller(["name", "reminder"])
        self.assertEqual(f.fill_from_text("my name is Ada"), ["name"])
        self.assertFalse(f.complete); f.fill_next("water plants"); self.assertTrue(f.complete)
    def test_fallback_handler(self):
        h = FallbackHandler(escalation_after=2)
        self.assertFalse(h.should_escalate(1)); self.assertTrue(h.should_escalate(3))
        self.assertTrue(len(h.suggestions_for(3)) > 1)
    def test_policy(self):
        engine = default_policy()
        from chatbot_platform.models import Session
        s = Session(state="collecting_slots")
        rule = engine.evaluate("cancel", s, None)
        self.assertEqual(rule.action, "cancel")
        custom = PolicyEngine([PolicyRule("r", lambda t, s, p: "banana" in t, "respond", "no", priority=5)])
        self.assertEqual(custom.evaluate("a banana", s, None).response, "no")
    def test_session_manager(self):
        m = SessionManager(ttl_seconds=10); s = m.create("u1")
        self.assertEqual(m.get(s.id).user_id, "u1"); self.assertEqual(m.count(), 1)
        self.assertTrue(m.delete(s.id))
        with self.assertRaises(SessionNotFoundError): m.get("missing")
        s2 = m.create(); s2.updated_at -= 100
        self.assertEqual(m.prune_expired(), 1)

if __name__ == "__main__": unittest.main()
