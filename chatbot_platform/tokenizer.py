"""Tokenization utilities."""
from __future__ import annotations
import re
from collections import Counter
from .normalizer import normalize_for_matching

STOPWORDS = frozenset("""a an the and or but if then else of at by for with about into through after over between out against during without before under around among i you he she it we they me him her us them my your his its our their this that these those am is are was were be been being have has had do does did will would shall should can could may might must to from in on as so than too very just""".split())

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?|[\u0600-\u06FF]+", re.IGNORECASE)

def tokenize(text: str, *, remove_stopwords=False, min_len=1) -> list[str]:
    toks = _TOKEN_RE.findall(normalize_for_matching(text or ""))
    toks = [t for t in toks if len(t) >= min_len]
    if remove_stopwords:
        toks = [t for t in toks if t not in STOPWORDS]
    return toks

def ngrams(tokens: list[str], n: int = 2) -> list[str]:
    if n <= 1: return list(tokens)
    return [" ".join(tokens[i:i+n]) for i in range(len(tokens)-n+1)]

def all_ngrams(tokens: list[str], max_n: int = 2) -> list[str]:
    out = []
    for n in range(1, max_n+1):
        out.extend(ngrams(tokens, n))
    return out

def term_frequencies(text: str) -> Counter:
    return Counter(tokenize(text))

def vocabulary(texts) -> set[str]:
    vocab = set()
    for t in texts: vocab.update(tokenize(t))
    return vocab

def jaccard(a, b) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb: return 1.0
    if not sa or not sb: return 0.0
    return len(sa & sb) / len(sa | sb)
