# API reference

## `ChatbotAPI(config=None, definitions=None)`

`config` is a `ChatbotConfig` or dict; `definitions` defaults to the 18
built-in intents.

### Chat & sessions
- `create_session(user_id="anonymous") -> {"session_id", "user_id", "state"}`
- `chat(text, session_id=None, user_id="anonymous") -> dict` with keys
  `text, session_id, intent, confidence, state, entities, sentiment,
  suggestions, slots, metadata`. Creates a session if none is given.
- `analyze(text) -> dict` — NLU only (`normalized, tokens, entities, intent,
  confidence, scores, sentiment, language, is_question`); no state change.
- `get_session(id)`, `list_sessions()`, `delete_session(id)`, `reset_session(id)`

### Intents
- `list_intents() -> list[dict]`
- `add_intent(definition_dict) -> dict` — validated, then classifier retrains
- `remove_intent(name) -> bool`

### Insight
- `health() -> {status, version, bot_name, intents, sessions, trained}`
- `stats() -> {sessions, turns, avg_turns_per_session, intent_counts,
  top_intent, fallback_count, fallback_rate, avg_confidence, entity_counts}`
- `report(format="markdown"|"json"|"csv") -> str`
- `evaluate()`, `holdout_evaluation()`, `dataset_report()`, `search(keyword)`

### Persistence
- `export_sessions(path)` / `import_sessions(path) -> int`
- `export_intents(path)` / `import_intents(path) -> int`

## CLI

```bash
python3 -m chatbot_platform chat "hello" [--session ID] [--json]
python3 -m chatbot_platform demo | interactive | intents
python3 -m chatbot_platform analyze "message"
python3 -m chatbot_platform evaluate | validate | stats
python3 -m chatbot_platform report --format markdown|json|csv
```

## Errors

All errors derive from `ChatbotError`: `ValidationError`,
`SessionNotFoundError`, `IntentNotFoundError`, `TemplateError`,
`PersistenceError`, `TrainingError`, `SlotValidationError`.
