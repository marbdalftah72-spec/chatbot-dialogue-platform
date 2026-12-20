import os, tempfile, unittest
from chatbot_platform import ChatbotAPI
from chatbot_platform.persistence import SQLiteSessionStore, save_sessions_json, load_sessions_json
from chatbot_platform.models import Session, IntentDefinition
from chatbot_platform.validation import validate_dataset, validate_message
from chatbot_platform.training import split_examples, evaluate, examples_from_definitions
from chatbot_platform.intents import IntentClassifier, default_intents
from chatbot_platform.analytics import analyze_sessions, intent_distribution
from chatbot_platform.errors import ValidationError, PersistenceError

class TestPersistence(unittest.TestCase):
    def test_json_round_trip(self):
        api = ChatbotAPI(); sid = api.create_session()["session_id"]
        api.chat("my name is Ada", sid)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sessions.json")
            api.export_sessions(path)
            api2 = ChatbotAPI(); self.assertEqual(api2.import_sessions(path), 1)
            self.assertIn("Ada", api2.chat("what is my name", sid)["text"])
    def test_intents_json_round_trip(self):
        api = ChatbotAPI()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "intents.json"); api.export_intents(path)
            api2 = ChatbotAPI(definitions=[IntentDefinition("greeting", ["hello"], [], ["hi"])])
            n = api2.import_intents(path); self.assertGreaterEqual(n, 10)
            self.assertEqual(api2.chat("tell me a joke")["intent"], "joke")
    def test_sqlite_store(self):
        store = SQLiteSessionStore()
        s = Session(user_id="u1"); s.slots["name"] = "Ada"
        store.save(s); self.assertEqual(store.count(), 1)
        loaded = store.load(s.id); self.assertEqual(loaded.slots["name"], "Ada")
        self.assertTrue(store.delete(s.id)); self.assertIsNone(store.load(s.id)); store.close()
    def test_load_missing_file(self):
        with self.assertRaises(PersistenceError): load_sessions_json("/nonexistent/nope.json")
    def test_session_serialization(self):
        s = Session(user_id="u"); d = s.to_dict()
        self.assertEqual(Session.from_dict(d).id, s.id)

class TestValidationTrainingAnalytics(unittest.TestCase):
    def test_validate_dataset_duplicates(self):
        dup = [IntentDefinition("greeting", ["hi"], [], ["hello"]),
               IntentDefinition("greeting", ["hey"], [], ["hello"])]
        self.assertTrue(any("duplicate" in e for e in validate_dataset(dup)))
    def test_validate_dataset_missing_examples(self):
        self.assertTrue(validate_dataset([IntentDefinition("x_intent", [], [], ["y"])]))
    def test_validate_message(self):
        self.assertEqual(validate_message("hi"), "hi")
        with self.assertRaises(ValidationError): validate_message(None)
    def test_split_deterministic(self):
        ex = [(f"text {i}", "greeting") for i in range(20)]
        a = split_examples(ex, seed=1); b = split_examples(ex, seed=1)
        self.assertEqual(a, b); self.assertEqual(len(a[0]) + len(a[1]), 20)
    def test_evaluate_confusion(self):
        clf = IntentClassifier().train(default_intents())
        r = evaluate(clf, [("hello", "greeting"), ("bye", "goodbye")])
        self.assertEqual(r["accuracy"], 1.0); self.assertIn("greeting", r["per_intent"])
    def test_examples_from_definitions(self):
        self.assertEqual(len(examples_from_definitions(default_intents())), 91)
    def test_analytics_empty(self):
        a = analyze_sessions([]); self.assertEqual(a["turns"], 0); self.assertEqual(a["fallback_rate"], 0.0)
    def test_intent_distribution_sums_to_one(self):
        api = ChatbotAPI(); sid = api.create_session()["session_id"]
        api.chat("hello", sid); api.chat("bye", sid)
        dist = intent_distribution(api.sessions.list_sessions())
        self.assertAlmostEqual(sum(dist.values()), 1.0, places=3)

if __name__ == "__main__": unittest.main()
