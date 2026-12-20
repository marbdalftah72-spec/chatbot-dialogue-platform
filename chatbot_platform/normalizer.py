"""Text normalization: case, accents, contractions, whitespace, punctuation."""
from __future__ import annotations
import re, unicodedata

CONTRACTIONS = {
    "i'm": "i am", "you're": "you are", "it's": "it is", "don't": "do not",
    "can't": "cannot", "won't": "will not", "isn't": "is not", "aren't": "are not",
    "didn't": "did not", "doesn't": "does not", "i'll": "i will", "i've": "i have",
    "that's": "that is", "what's": "what is", "let's": "let us", "couldn't": "could not",
    "shouldn't": "should not", "wouldn't": "would not", "haven't": "have not",
    "we're": "we are", "they're": "they are", "you'll": "you will", "i'd": "i would",
}

def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))

def expand_contractions(text: str) -> str:
    low = text.lower()
    for k, v in CONTRACTIONS.items():
        low = re.sub(rf"\b{re.escape(k)}\b", v, low)
    return low

def normalize(text: str, *, lower=True, strip_punct=False, accents=True) -> str:
    if text is None: return ""
    t = str(text).strip()
    t = expand_contractions(t)
    if accents: t = strip_accents(t)
    if lower: t = t.lower()
    t = re.sub(r"\s+", " ", t)
    if strip_punct:
        t = re.sub(r"[^\w\s@.\-]", " ", t)
        t = re.sub(r"\s+", " ", t).strip()
    return t.strip()

def normalize_for_matching(text: str) -> str:
    return normalize(text, strip_punct=True)

def collapse_repeated_chars(text: str, max_repeat=2) -> str:
    return re.sub(r"(.)\1{" + str(max_repeat) + r",}", r"\1" * max_repeat, text)

def is_question(text: str) -> bool:
    t = normalize(text)
    return t.endswith("?") or t.split(" ")[0] in {"what","who","when","where","why","how","which","can","could","do","does","is","are"} if t else False
