# Architecture

## Layers

1. **Text layer** — `normalizer` (case/accents/contractions), `tokenizer`
   (tokens, stopwords, n-grams).
2. **NLU layer** — `entities` (regex extraction with span de-duplication),
   `intents` (multinomial Naive Bayes over unigrams+bigrams plus keyword
   phrase boosts, softmax confidences), `sentiment` (lexicon + negation +
   intensifiers), `language` (script/stopwords), combined by `pipeline`.
3. **Dialogue layer** — `dialogue.DialogueManager` state machine
   (`idle`, `collecting_slots`, `confirming`, `completed`), `slots`
   (typed validation: text/number/email/date/choice/name), `context`
   (turn-TTL variables), `policy` (priority rules), `fallback`
   (escalation), `templates` (placeholder rendering + variant rotation),
   `calculator` (safe AST arithmetic).
4. **Platform layer** — `session` management with expiry, `analytics`,
   `reporting` (Markdown/JSON/CSV), `persistence` (JSON + SQLite),
   `validation`, `training` (split/evaluate/confusion), `config`.
5. **Interfaces** — `api.ChatbotAPI` facade and `cli` (`python -m chatbot_platform`).

## Message flow

Validation → policy rules → slot continuation → calculation/name shortcuts →
NLU pipeline → confidence gate (fallback) → required slots → template
response → history/analytics. Every turn records intent, confidence, state
before/after, and entities, which powers analytics and reports.

## Design choices

- **Stdlib only**: `dataclasses`, `re`, `math`, `ast`, `json`, `sqlite3`,
  `argparse`, `collections`. Nothing to install; runs anywhere Python 3.10+ does.
- **Deterministic**: no randomness in responses (template rotation is
  counter-based), training splits are seeded.
- **Serializable state**: sessions, turns, entities and intent definitions all
  round-trip through `to_dict`/`from_dict`, so JSON/SQLite persistence and
  API responses share one shape.
- **Fail loudly on bad data**: invalid intent names, empty examples, duplicate
  intents, oversized messages and invalid config raise typed errors
  (`chatbot_platform.errors`) instead of being silently accepted.
