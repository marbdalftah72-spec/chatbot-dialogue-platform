"""Intent classification: multinomial Naive Bayes + keyword boosts."""
from __future__ import annotations
import math
from collections import Counter, defaultdict
from .models import IntentDefinition, IntentPrediction
from .tokenizer import tokenize, all_ngrams
from .errors import IntentNotFoundError, TrainingError

class IntentClassifier:
    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.definitions: dict[str, IntentDefinition] = {}
        self._doc_counts = Counter()
        self._token_counts: dict[str, Counter] = defaultdict(Counter)
        self._vocab: set[str] = set()
        self._total_docs = 0
        self.trained = False

    def add_intent(self, definition: IntentDefinition):
        self.definitions[definition.name] = definition
        return definition

    def remove_intent(self, name: str):
        if name not in self.definitions: raise IntentNotFoundError(name)
        del self.definitions[name]

    def get_intent(self, name: str) -> IntentDefinition:
        if name not in self.definitions: raise IntentNotFoundError(name)
        return self.definitions[name]

    def list_intents(self) -> list[str]:
        return sorted(self.definitions)

    def train(self, definitions=None):
        if definitions:
            for d in definitions: self.add_intent(d)
        if not self.definitions: raise TrainingError("no intents to train on")
        self._doc_counts, self._token_counts, self._vocab, self._total_docs = Counter(), defaultdict(Counter), set(), 0
        for name, d in self.definitions.items():
            examples = d.examples or [name.replace("_", " ")]
            for ex in examples:
                toks = all_ngrams(tokenize(ex), 2)
                self._doc_counts[name] += 1; self._total_docs += 1
                for t in toks:
                    self._token_counts[name][t] += 1; self._vocab.add(t)
            for kw in d.keywords:
                for t in all_ngrams(tokenize(kw), 2):
                    self._token_counts[name][t] += 2; self._vocab.add(t)
        self.trained = True
        return self

    def _log_scores(self, text: str) -> dict[str, float]:
        if not self.trained: self.train()
        toks = all_ngrams(tokenize(text), 2)
        vocab_size = max(1, len(self._vocab))
        scores = {}
        for name in self.definitions:
            total_tokens = sum(self._token_counts[name].values())
            denom = total_tokens + self.alpha * vocab_size
            s = math.log((self._doc_counts[name] + self.alpha) / (self._total_docs + self.alpha * len(self.definitions)))
            for t in toks:
                s += math.log((self._token_counts[name].get(t, 0) + self.alpha) / denom)
            # keyword phrase boost
            low = " " + " ".join(tokenize(text)) + " "
            for kw in self.definitions[name].keywords:
                if f" {' '.join(tokenize(kw))} " in low: s += 2.0
            scores[name] = s
        return scores

    def predict(self, text: str) -> IntentPrediction:
        if not (text or "").strip():
            return IntentPrediction("fallback", 0.0, {})
        scores = self._log_scores(text)
        # softmax over log scores
        m = max(scores.values())
        exps = {k: math.exp(v - m) for k, v in scores.items()}
        total = sum(exps.values()) or 1.0
        probs = {k: round(v / total, 6) for k, v in exps.items()}
        best = max(probs, key=probs.get)
        return IntentPrediction(best, probs[best], probs)

    def top_k(self, text: str, k: int = 3) -> list[IntentPrediction]:
        pred = self.predict(text)
        ranked = sorted(pred.scores.items(), key=lambda x: -x[1])[:k]
        return [IntentPrediction(n, c, pred.scores) for n, c in ranked]

def default_intents() -> list[IntentDefinition]:
    return [
        IntentDefinition("greeting", ["hello","hi","hey there","good morning","good afternoon","good evening","hello there","hi bot"],
            ["hello","hi","hey","good morning"], ["Hello! How can I help you today?","Hi there! What can I do for you?","Hello{name_part}! How can I help?"], description="Greet the user"),
        IntentDefinition("goodbye", ["bye","goodbye","see you later","see you soon","good night","bye bye"],
            ["bye","goodbye","see you"], ["Goodbye! Have a great day.","See you soon!"], description="End conversation"),
        IntentDefinition("help", ["help","what can you do","show me options","i need help","menu","commands","what do you do"],
            ["help","menu","options","commands"], ["I can chat, answer questions, do calculations, remember your name, and track a conversation. Try: 'calculate 12 * 8', 'my name is Ada', or 'tell me a joke'."], description="Show capabilities"),
        IntentDefinition("thanks", ["thank you","thanks","thanks a lot","thank you so much","great thanks"],
            ["thank","thanks"], ["You are welcome!","Anytime! Happy to help."], description="Thank the bot"),
        IntentDefinition("joke", ["tell me a joke","make me laugh","say something funny","joke please","another joke"],
            ["joke","funny","laugh"], ["Why do programmers prefer dark mode? Because light attracts bugs.","I told my computer I needed a break, and it said: no problem, I will go to sleep.","Why did the developer go broke? Because they used up all their cache."], description="Tell a joke"),
        IntentDefinition("name_introduction", ["my name is ada","call me sam","i am alex","my name is maria"],
            ["my name is","call me"], ["Nice to meet you, {name}! I will remember that."], required_slots=["name"], description="User shares name"),
        IntentDefinition("ask_name", ["what is my name","do you know my name","what do you call me"],
            ["my name"], ["Your name is {name}.","You have not told me your name yet. What should I call you?"], description="Recall name"),
        IntentDefinition("calculate", ["calculate 2 plus 2","what is 12 times 8","compute 100 divided by 4","calculate 5 + 3"],
            ["calculate","compute","plus","times","divided"], ["The result is {result}."], description="Arithmetic"),
        IntentDefinition("time_query", ["what time is it","current time","tell me the time","what is the time now"],
            ["time"], ["The current time is {time}."], description="Current time"),
        IntentDefinition("date_query", ["what is the date","what day is it today","today date","current date"],
            ["date","today"], ["Today is {date}."], description="Current date"),
        IntentDefinition("feedback", ["great job","that was helpful","excellent work","this is amazing","well done","i love this"],
            ["great job","helpful","excellent","amazing"], ["Thank you for the kind feedback!"], description="Positive feedback"),
        IntentDefinition("complaint", ["this is terrible","that was wrong","i am unhappy","this does not work","awful experience","i hate this"],
            ["terrible","awful","unhappy","wrong"], ["I am sorry about that. Tell me what went wrong and I will try to fix it."], description="Complaint"),
        IntentDefinition("affirm", ["yes","yeah","yep","sure","okay","correct","absolutely"],
            ["yes","yeah","sure"], ["Great!"], description="Affirmation"),
        IntentDefinition("deny", ["no","nope","not really","never","incorrect"],
            ["no","nope"], ["Understood."], description="Negation"),
        IntentDefinition("cancel", ["cancel","stop","forget it","never mind","abort"],
            ["cancel","stop","forget it","never mind"], ["Okay, cancelled."], description="Cancel current flow"),
        IntentDefinition("weather_query", ["what is the weather","weather today","will it rain","temperature outside"],
            ["weather","rain","temperature"], ["I do not have live weather data, but I can help with calculations, jokes, and conversation."], description="Weather (no live data)"),
        IntentDefinition("who_are_you", ["who are you","what are you","your name","are you a robot"],
            ["who are you","robot"], ["I am a dialogue assistant built with the Chatbot Dialogue Platform."], description="Bot identity"),
        IntentDefinition("reminder", ["remind me to call","set a reminder","remind me tomorrow","create reminder"],
            ["remind","reminder"], ["Reminder noted: {reminder}."], required_slots=["reminder"], description="Set a reminder note"),
    ]
