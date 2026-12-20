import unittest
from chatbot_platform.normalizer import normalize, expand_contractions, strip_accents, is_question
from chatbot_platform.tokenizer import tokenize, ngrams, jaccard, vocabulary
from chatbot_platform.entities import extract_entities, extract_name, entities_by_type
from chatbot_platform.sentiment import analyze_sentiment
from chatbot_platform.language import detect_language
from chatbot_platform.calculator import evaluate_expression, extract_expression, calculate_from_text
from chatbot_platform.intents import IntentClassifier, default_intents
from chatbot_platform.pipeline import NLUPipeline

class TestNormalizer(unittest.TestCase):
    def test_lower_and_space(self): self.assertEqual(normalize("  Hello   WORLD "), "hello world")
    def test_contraction(self): self.assertIn("do not", expand_contractions("I don't know"))
    def test_accents(self): self.assertEqual(strip_accents("café"), "cafe")
    def test_is_question(self):
        self.assertTrue(is_question("What is this?")); self.assertFalse(is_question("hello there"))

class TestTokenizer(unittest.TestCase):
    def test_tokenize(self): self.assertEqual(tokenize("Hello, world! 42"), ["hello", "world", "42"])
    def test_stopwords(self): self.assertEqual(tokenize("the cat and the dog", remove_stopwords=True), ["cat", "dog"])
    def test_ngrams(self): self.assertEqual(ngrams(["a", "b", "c"], 2), ["a b", "b c"])
    def test_jaccard(self):
        self.assertEqual(jaccard(["a"], ["a"]), 1.0); self.assertEqual(jaccard(["a"], ["b"]), 0.0)
    def test_vocabulary(self): self.assertEqual(vocabulary(["hi there", "hi friend"]), {"hi", "there", "friend"})

class TestEntities(unittest.TestCase):
    def test_email(self):
        e = extract_entities("write to ada@example.com please")
        self.assertEqual(e[0].type, "email"); self.assertEqual(e[0].value, "ada@example.com")
    def test_date_and_time(self):
        types = [e.type for e in extract_entities("on 2026-12-20 at 14:30")]
        self.assertIn("date", types); self.assertIn("time", types)
    def test_money_percent_number(self):
        by = entities_by_type(extract_entities("paid $25.50, that is 50% of 51"))
        self.assertEqual(by["money"][0].normalized, 25.50)
        self.assertEqual(by["percent"][0].normalized, 50.0)
    def test_url_hashtag_mention(self):
        types = {e.type for e in extract_entities("see https://example.com #ai @ada")}
        self.assertTrue({"url", "hashtag", "mention"} <= types)
    def test_number_not_double_counted_in_date(self):
        nums = [e for e in extract_entities("2026-12-20") if e.type == "number"]
        self.assertEqual(nums, [])
    def test_extract_name(self):
        self.assertEqual(extract_name("my name is Ada Lovelace"), "Ada Lovelace")
        self.assertIsNone(extract_name("i am happy"))

class TestSentimentLanguage(unittest.TestCase):
    def test_positive(self): self.assertEqual(analyze_sentiment("this is great and wonderful").label, "positive")
    def test_negative(self): self.assertEqual(analyze_sentiment("this is terrible and awful").label, "negative")
    def test_negation(self): self.assertEqual(analyze_sentiment("this is not good").label, "negative")
    def test_neutral(self): self.assertEqual(analyze_sentiment("the table is wooden").label, "neutral")
    def test_language_en_es_fr(self):
        self.assertEqual(detect_language("hello thank you"), "en")
        self.assertEqual(detect_language("hola gracias"), "es")
        self.assertEqual(detect_language("bonjour merci"), "fr")
    def test_language_arabic(self): self.assertEqual(detect_language("مرحبا شكرا"), "ar")

class TestCalculator(unittest.TestCase):
    def test_arithmetic(self): self.assertEqual(evaluate_expression("12 * 8 + 4"), 100)
    def test_parentheses(self): self.assertEqual(evaluate_expression("(2 + 3) * 4"), 20)
    def test_rejects_code(self):
        with self.assertRaises(ValueError): evaluate_expression("__import__('os')")
    def test_extract_words(self): self.assertEqual(calculate_from_text("what is 100 divided by 4"), 25)
    def test_extract_none(self): self.assertIsNone(extract_expression("hello there"))

class TestClassifier(unittest.TestCase):
    def setUp(self): self.clf = IntentClassifier().train(default_intents())
    def test_greeting(self): self.assertEqual(self.clf.predict("hello there").intent, "greeting")
    def test_goodbye(self): self.assertEqual(self.clf.predict("bye bye").intent, "goodbye")
    def test_joke(self): self.assertEqual(self.clf.predict("tell me a joke").intent, "joke")
    def test_confidence_range(self):
        p = self.clf.predict("hello"); self.assertTrue(0 <= p.confidence <= 1)
        self.assertAlmostEqual(sum(p.scores.values()), 1.0, places=3)
    def test_top_k_sorted(self):
        top = self.clf.top_k("hello there", 3)
        self.assertEqual(len(top), 3); self.assertGreaterEqual(top[0].confidence, top[1].confidence)
    def test_empty_is_fallback(self): self.assertEqual(self.clf.predict("").intent, "fallback")
    def test_pipeline(self):
        r = NLUPipeline(self.clf).process("Hello there, write to ada@example.com")
        self.assertEqual(r.intent, "greeting"); self.assertEqual(r.entities[0].type, "email")
        self.assertEqual(r.language, "en")

if __name__ == "__main__": unittest.main()
