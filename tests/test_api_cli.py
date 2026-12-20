import io, json, unittest
from chatbot_platform import ChatbotAPI
from chatbot_platform.cli import main
from chatbot_platform.errors import ValidationError
from chatbot_platform.config import ChatbotConfig

class TestAPI(unittest.TestCase):
    def setUp(self): self.api = ChatbotAPI()
    def test_health(self):
        h = self.api.health(); self.assertEqual(h["status"], "ok"); self.assertGreaterEqual(h["intents"], 10)
    def test_chat_creates_session(self):
        r = self.api.chat("hello"); self.assertTrue(r["session_id"]); self.assertEqual(r["intent"], "greeting")
    def test_analyze_no_state_change(self):
        r = self.api.analyze("tell me a joke"); self.assertEqual(r["intent"], "joke")
        self.assertEqual(self.api.stats()["sessions"], 0)
    def test_add_and_remove_intent(self):
        self.api.add_intent({"name": "opening_hours", "examples": ["when do you open", "opening hours please"],
                             "keywords": ["opening hours"], "responses": ["We open at nine."]})
        self.assertEqual(self.api.chat("when do you open")["intent"], "opening_hours")
        self.assertTrue(self.api.remove_intent("opening_hours"))
    def test_invalid_intent_rejected(self):
        with self.assertRaises(ValidationError):
            self.api.add_intent({"name": "Bad Name!", "examples": ["x"], "responses": ["y"]})
    def test_message_too_long(self):
        with self.assertRaises(ValidationError): self.api.chat("x" * 5000)
    def test_config_validation(self):
        with self.assertRaises(ValidationError): ChatbotConfig(confidence_threshold=2).validate()
        self.assertEqual(ChatbotConfig.from_dict({"bot_name": "Ada"}).bot_name, "Ada")
    def test_evaluate_accuracy(self):
        r = self.api.evaluate(); self.assertGreater(r["accuracy"], 0.8); self.assertEqual(r["total"], 91)
    def test_holdout_evaluation(self):
        r = self.api.holdout_evaluation(); self.assertGreater(r["accuracy"], 0.5)
        self.assertEqual(r["train_size"] + r["test_size"], 91)
    def test_dataset_report_valid(self):
        r = self.api.dataset_report(); self.assertTrue(r["valid"]); self.assertEqual(r["errors"], [])
    def test_search_history(self):
        sid = self.api.create_session()["session_id"]
        self.api.chat("tell me a joke", sid)
        self.assertTrue(self.api.search("joke"))
    def test_stats_and_reports(self):
        sid = self.api.create_session()["session_id"]
        self.api.chat("hello", sid); self.api.chat("bye", sid)
        stats = self.api.stats(); self.assertEqual(stats["turns"], 2)
        self.assertIn("# Chatbot Dialogue Report", self.api.report("markdown"))
        self.assertIn("greeting", self.api.report("csv"))
        self.assertEqual(json.loads(self.api.report("json"))["analytics"]["turns"], 2)

class TestCLI(unittest.TestCase):
    def run_cli(self, argv):
        out = io.StringIO(); code = main(argv, out=out); return code, out.getvalue()
    def test_chat(self):
        code, out = self.run_cli(["chat", "hello"]); self.assertEqual(code, 0); self.assertIn("Hello", out)
    def test_chat_json(self):
        code, out = self.run_cli(["chat", "--json", "hello"])
        self.assertEqual(json.loads(out)["intent"], "greeting")
    def test_demo(self):
        code, out = self.run_cli(["demo"]); self.assertIn("Ada", out); self.assertIn("96", out)
    def test_intents(self):
        code, out = self.run_cli(["intents"]); self.assertIn("greeting", out)
    def test_analyze(self):
        code, out = self.run_cli(["analyze", "hello", "there"])
        self.assertEqual(json.loads(out)["intent"], "greeting")
    def test_evaluate_and_validate(self):
        self.assertIn("accuracy", self.run_cli(["evaluate"])[1])
        code, out = self.run_cli(["validate"]); self.assertEqual(code, 0)
    def test_report_and_stats(self):
        self.assertIn("Report", self.run_cli(["report"])[1])
        self.assertIn("turns", self.run_cli(["stats"])[1])

if __name__ == "__main__": unittest.main()
