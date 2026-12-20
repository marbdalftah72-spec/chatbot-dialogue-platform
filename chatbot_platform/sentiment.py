"""Lexicon sentiment analysis with negation and intensifiers."""
from __future__ import annotations
from dataclasses import dataclass
from .tokenizer import tokenize

POSITIVE = {"good","great","excellent","amazing","awesome","happy","love","like","thanks","thank","perfect","wonderful","fantastic","nice","best","glad","pleased","helpful","brilliant","superb","enjoy","beautiful","success","win","cool","fun"}
NEGATIVE = {"bad","terrible","awful","hate","sad","angry","worst","horrible","poor","useless","broken","fail","failed","error","problem","wrong","stupid","annoying","disappointed","frustrating","slow","ugly","boring","dislike","never"}
INTENSIFIERS = {"very":1.5,"really":1.5,"extremely":2.0,"so":1.3,"absolutely":2.0,"totally":1.6}
NEGATORS = {"not","no","never","cannot","n't"}

@dataclass
class SentimentResult:
    label: str; score: float; positive: int = 0; negative: int = 0
    def to_dict(self): return {"label":self.label,"score":self.score,"positive":self.positive,"negative":self.negative}

def analyze_sentiment(text: str) -> SentimentResult:
    toks = tokenize(text or "")
    score, pos, neg = 0.0, 0, 0
    for i, t in enumerate(toks):
        weight = 1.0
        if i and toks[i-1] in INTENSIFIERS: weight = INTENSIFIERS[toks[i-1]]
        negated = any(toks[j] in NEGATORS for j in range(max(0,i-2), i))
        if t in POSITIVE:
            pos += 1; score += (-weight if negated else weight)
        elif t in NEGATIVE:
            neg += 1; score += (weight if negated else -weight)
    # normalize roughly to [-1, 1]
    norm = max(-1.0, min(1.0, score / 3.0)) if score else 0.0
    label = "positive" if norm > 0.1 else "negative" if norm < -0.1 else "neutral"
    return SentimentResult(label=label, score=round(norm,4), positive=pos, negative=neg)

def sentiment_label(text: str) -> str:
    return analyze_sentiment(text).label
