# Chatbot Dialogue Platform

A dependency-free (Python standard library only) chatbot / dialogue
platform: NLU pipeline, Naive Bayes intent classification, entity extraction,
sentiment and language detection, slot filling, a dialogue state machine,
policy rules, response templates, fallback escalation, sessions with
expiring context, analytics, Markdown/JSON/CSV reporting, JSON + SQLite
persistence, training-data validation and evaluation, an API-like facade,
and a command-line interface.

No third-party packages, no network calls, no API keys. Python 3.10+.

## Quick start

```bash
cd project19-chatbot-dialogue-platform
python3 -m chatbot_platform demo
python3 -m chatbot_platform chat "hello there"
python3 -m chatbot_platform chat --json "calculate 12 * 8"
python3 -m chatbot_platform interactive
python3 -m chatbot_platform intents
python3 -m chatbot_platform analyze "my name is Ada, write to ada@example.com"
python3 -m chatbot_platform evaluate
python3 -m chatbot_platform validate
python3 -m chatbot_platform report --format markdown
python3 -m chatbot_platform stats
```

Demo conversation:

```text
You: hello
Bot [greeting 0.77]: Hello! How can I help you today?
You: my name is Ada
Bot [name_introduction 0.98]: Nice to meet you, Ada! I will remember that.
You: what is my name
Bot [ask_name 0.97]: Your name is Ada.
You: calculate 12 * 8
Bot [calculate 0.90]: The result is 96.
You: tell me a joke
Bot [joke 0.99]: Why do programmers prefer dark mode? Because light attracts bugs.
You: remind me to water the plants
Bot [reminder 0.98]: Reminder noted: water the plants.
You: thank you
Bot [thanks 0.92]: You are welcome!
You: bye
Bot [goodbye 0.75]: Goodbye! Have a great day.
```

## Python API

```python
from chatbot_platform import ChatbotAPI

api = ChatbotAPI()                                   # 18 built-in intents, trained
session = api.create_session(user_id="ada")["session_id"]

print(api.chat("hello", session))
# {'text': 'Hello! How can I help you today?', 'intent': 'greeting',
#  'confidence': 0.77, 'state': 'idle', 'entities': [], 'sentiment': 'neutral', ...}

api.chat("my name is Ada Lovelace", session)
print(api.chat("what is my name", session)["text"])  # Your name is Ada Lovelace.
print(api.chat("what is 100 divided by 4", session)["text"])  # The result is 25.

# NLU only, no dialogue state:
print(api.analyze("write to ada@example.com on 2026-12-20"))

# Extend the bot at runtime (validated, then retrained):
api.add_intent({
    "name": "opening_hours",
    "examples": ["when do you open", "opening hours please"],
    "keywords": ["opening hours"],
    "responses": ["We open at nine."],
})

print(api.health())        # status, version, intent/session counts
print(api.stats())         # turns, intent counts, fallback rate, avg confidence
print(api.report("markdown"))
print(api.evaluate())      # accuracy on training examples
print(api.holdout_evaluation())

api.export_sessions("sessions.json")
api.export_intents("intents.json")
```

## What it can do out of the box

18 intents: `greeting`, `goodbye`, `help`, `thanks`, `joke`,
`name_introduction`, `ask_name`, `calculate`, `time_query`, `date_query`,
`feedback`, `complaint`, `affirm`, `deny`, `cancel`, `weather_query`
(honestly reports no live data), `who_are_you`, `reminder`.

Dialogue behaviours:

- **Slot filling** — `remind me` asks *"What should I remind you about?"* and
  treats the next message as the answer; inline values
  (`remind me to water the plants`) are extracted immediately.
- **Memory** — a shared name is stored in session context and recalled later;
  context variables can carry turn-based TTL expiry.
- **Calculation** — safe AST arithmetic (`calculate 12 * 8`,
  `what is 100 divided by 4`); code-like input is rejected, never `eval`ed.
- **Fallback escalation** — unknown input gets a rephrase request, then
  suggestions (`help`, `tell me a joke`, ...); the counter resets on success.
- **Cancellation** — `cancel` / `never mind` aborts an in-progress slot flow.
- **Policy rules** — empty-message and cancel rules run before intent handling;
  custom rules with priorities can be registered.

## Architecture

```text
message
  -> validation (length)
  -> policy rules (empty / cancel / custom)
  -> slot-filling continuation (if collecting_slots)
  -> calculation & name shortcuts (strong signals)
  -> NLU pipeline: normalize -> tokenize -> entities -> Naive Bayes intent
                   -> sentiment -> language
  -> confidence gate -> fallback escalation
  -> required-slot check -> prompt for missing slots
  -> template response (variant rotation, {name} {time} {date} {result} ...)
  -> history + analytics
```

### Modules (`chatbot_platform/`, 25 modules)

| Module | Responsibility |
| --- | --- |
| `errors` | Exception hierarchy |
| `models` | `Session`, `Turn`, `Response`, `Entity`, `IntentDefinition`, ... |
| `normalizer` | Case, accents, contractions, question detection |
| `tokenizer` | Tokens, stopwords, n-grams, Jaccard |
| `entities` | Email, URL, date, time, money, percent, hashtag, mention, quoted, number, name |
| `intents` | Multinomial Naive Bayes classifier + keyword boosts, default intents |
| `sentiment` | Lexicon sentiment with negation/intensifiers |
| `language` | Script + stopword language detection (en/es/fr/de/ar) |
| `calculator` | Safe AST arithmetic, word-operator parsing |
| `slots` | Slot definitions, typed validation, `SlotFiller` |
| `context` | Context variables with turn TTL |
| `templates` | `{placeholder}` rendering, variant rotation |
| `config` | `ChatbotConfig` with validation |
| `session` | `SessionManager`, expiry pruning |
| `policy` | Priority rule engine |
| `fallback` | Escalating fallback messages/suggestions |
| `validation` | Intent/dataset/message validation + dataset report |
| `pipeline` | `NLUPipeline` combining all NLU stages |
| `dialogue` | `DialogueManager` state machine |
| `analytics` | Intent/entity counts, fallback rate, history search |
| `reporting` | Markdown / JSON / CSV reports |
| `persistence` | JSON import/export, SQLite session store |
| `training` | Train/test split, accuracy, per-intent + confusion evaluation |
| `api` | `ChatbotAPI` facade |
| `cli` | `python -m chatbot_platform ...` |

## Configuration

```python
from chatbot_platform import ChatbotAPI, ChatbotConfig
api = ChatbotAPI(ChatbotConfig(bot_name="Ada", confidence_threshold=0.3,
                               max_message_length=500, session_ttl_seconds=1800))
```

Invalid configuration raises `ValidationError` immediately.

## Custom intents & data

Intent definitions are plain dicts/JSON (`data/sample_intents.json` shows the
exported built-in set):

```json
{"name": "opening_hours", "examples": ["when do you open"],
 "keywords": ["opening hours"], "responses": ["We open at nine."],
 "required_slots": [], "description": "Opening hours"}
```

Names must be `lowercase_with_underscores`; every intent needs examples and
responses. `api.dataset_report()` / `python3 -m chatbot_platform validate`
checks duplicates, empty examples, and missing responses.

## Persistence

```python
api.export_sessions("sessions.json"); api.import_sessions("sessions.json")
api.export_intents("intents.json");   api.import_intents("intents.json")

from chatbot_platform.persistence import SQLiteSessionStore
store = SQLiteSessionStore("sessions.db")
store.save(session); store.load(session_id); store.load_all()
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

87 tests cover normalization, tokenization, entities, sentiment, language,
calculator safety, classification, dialogue flows (slots, cancel, fallback,
memory, session isolation), context TTL, templates, policy, API, CLI,
persistence round-trips, validation, training/evaluation, and analytics.

## Project layout

```text
project19-chatbot-dialogue-platform/
├── chatbot_platform/   # 25-module source package
├── tests/              # unittest suite (87 tests)
├── docs/               # architecture, API, dialogue design, training
├── examples/           # runnable example scripts
├── data/               # sample_intents.json (exported built-in intents)
├── pyproject.toml
├── README.md
├── LICENSE             # MIT
└── .gitignore
```

## Limitations (honest)

- The classifier is Naive Bayes over word unigrams/bigrams — strong for
  command-style bots, not a substitute for a large language model.
- Weather/time answers use local clock only; there is no live external data.
- Sessions are in-memory unless exported or stored via the SQLite store.

## License

MIT — see [LICENSE](LICENSE).


## 🖼️ Project Snapshot

<p align="center"><img src="https://capsule-render.vercel.app/api?type=waving&color=0:11998e,100:38ef7d&height=160&section=header&text=Chatbot%20Dialogue%20Platform&fontSize=36&fontColor=ffffff&animation=fadeIn" alt="Chatbot Dialogue Platform cover" width="100%"/></p>

<p align="center"><a href="https://github.com/marbdalftah72-spec/chatbot-dialogue-platform"><img src="https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=chatbot-dialogue-platform&theme=tokyonight&hide_border=true" alt="Chatbot Dialogue Platform card"/></a></p>

<p align="center"><a href="https://marbdalftah72-spec.github.io/portfolio/">🌐 Portfolio</a> · <a href="https://github.com/marbdalftah72-spec">GitHub Profile</a></p>
