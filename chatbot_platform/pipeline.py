"""NLU pipeline: normalize -> tokenize -> entities -> intent -> sentiment -> language."""
from __future__ import annotations
from dataclasses import dataclass, field
from .normalizer import normalize, is_question
from .tokenizer import tokenize
from .entities import extract_entities
from .sentiment import analyze_sentiment
from .language import detect_language

@dataclass
class PipelineResult:
    original: str
    normalized: str
    tokens: list = field(default_factory=list)
    entities: list = field(default_factory=list)
    intent: str = "fallback"
    confidence: float = 0.0
    scores: dict = field(default_factory=dict)
    sentiment: str = "neutral"
    sentiment_score: float = 0.0
    language: str = "en"
    is_question: bool = False
    def to_dict(self):
        return {"original":self.original,"normalized":self.normalized,"tokens":self.tokens,
                "entities":[e.to_dict() for e in self.entities],"intent":self.intent,
                "confidence":self.confidence,"scores":self.scores,"sentiment":self.sentiment,
                "sentiment_score":self.sentiment_score,"language":self.language,"is_question":self.is_question}

class NLUPipeline:
    def __init__(self, classifier):
        self.classifier = classifier
    def process(self, text: str) -> PipelineResult:
        text = text or ""
        pred = self.classifier.predict(text)
        sent = analyze_sentiment(text)
        return PipelineResult(
            original=text, normalized=normalize(text), tokens=tokenize(text),
            entities=extract_entities(text), intent=pred.intent, confidence=pred.confidence,
            scores=pred.scores, sentiment=sent.label, sentiment_score=sent.score,
            language=detect_language(text), is_question=is_question(text))
