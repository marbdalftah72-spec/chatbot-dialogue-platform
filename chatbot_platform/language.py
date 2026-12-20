"""Lightweight language detection by script and stopwords."""
from __future__ import annotations
import re
from .tokenizer import tokenize

_STOP = {
    "en": {"the","is","are","what","how","hello","thank","please","you","and"},
    "es": {"el","la","es","que","hola","gracias","por","favor","como","los"},
    "fr": {"le","la","est","que","bonjour","merci","vous","comment","les","des"},
    "de": {"der","die","ist","und","hallo","danke","wie","das","ich","nicht"},
    "ar": {"ما","هو","كيف","مرحبا","شكرا","من","في","إلى","هذا","أنا"},
}
def detect_language(text: str) -> str:
    text = text or ""
    if re.search(r"[\u0600-\u06FF]", text):
        # Arabic script: distinguish by stopwords, default ar
        toks = set(re.findall(r"[\u0600-\u06FF]+", text))
        return "ar" if toks & _STOP["ar"] or toks else "ar"
    toks = set(tokenize(text))
    if not toks: return "unknown"
    scores = {lang: len(toks & words) for lang, words in _STOP.items() if lang != "ar"}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "en"
