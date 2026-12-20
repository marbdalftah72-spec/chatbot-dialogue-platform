"""Training-data handling and classifier evaluation."""
from __future__ import annotations
import random
from collections import Counter, defaultdict
from .intents import IntentClassifier
from .models import IntentDefinition

def examples_from_definitions(definitions) -> list[tuple[str, str]]:
    return [(ex, d.name) for d in definitions for ex in d.examples]

def split_examples(examples, test_ratio: float = 0.25, seed: int = 42):
    items = list(examples)
    random.Random(seed).shuffle(items)
    n_test = max(1, int(len(items) * test_ratio)) if items else 0
    return items[n_test:], items[:n_test]

def evaluate(classifier: IntentClassifier, examples) -> dict:
    if not examples: return {"accuracy": 0.0, "total": 0, "correct": 0, "per_intent": {}, "confusion": {}}
    correct, per_total, per_correct, confusion = 0, Counter(), Counter(), defaultdict(Counter)
    for text, expected in examples:
        predicted = classifier.predict(text).intent
        per_total[expected] += 1
        confusion[expected][predicted] += 1
        if predicted == expected:
            correct += 1; per_correct[expected] += 1
    per_intent = {name: {"total": per_total[name], "correct": per_correct[name],
                         "accuracy": round(per_correct[name] / per_total[name], 4)} for name in sorted(per_total)}
    return {"accuracy": round(correct / len(examples), 4), "total": len(examples), "correct": correct,
            "per_intent": per_intent,
            "confusion": {k: dict(v) for k, v in confusion.items()}}

def train_and_evaluate(definitions, test_ratio: float = 0.25, seed: int = 42) -> dict:
    """Hold-out evaluation: train on a subset of examples, test on the rest."""
    examples = examples_from_definitions(definitions)
    train_ex, test_ex = split_examples(examples, test_ratio, seed)
    by_intent = defaultdict(list)
    for text, name in train_ex: by_intent[name].append(text)
    train_defs = []
    for d in definitions:
        train_defs.append(IntentDefinition(name=d.name, examples=by_intent.get(d.name) or d.examples[:1],
                                           keywords=d.keywords, responses=d.responses,
                                           required_slots=d.required_slots, description=d.description))
    clf = IntentClassifier().train(train_defs)
    result = evaluate(clf, test_ex)
    result["train_size"] = len(train_ex); result["test_size"] = len(test_ex)
    return result
