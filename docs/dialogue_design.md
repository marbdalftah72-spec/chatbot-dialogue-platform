# Dialogue design guide

## States

| State | Meaning |
| --- | --- |
| `idle` | Waiting for a new request |
| `collecting_slots` | A required slot is missing; next message is its answer |
| `confirming` | Reserved for confirmation flows |
| `completed` | Flow finished (returns to `idle` for the next request) |

## Slot filling

Declare `required_slots` on an intent. Values found inline are extracted
(`remind me to water the plants`); missing ones are prompted one at a time
with typed validation (`name`, `email`, `date`, `number`, `choice`, `text`).
Invalid answers re-prompt with the reason; `cancel` aborts the flow.

```python
api.add_intent({
    "name": "book_room", "examples": ["book a room", "reserve a room"],
    "keywords": ["book a room"], "responses": ["Room booked for {date}."],
    "required_slots": [{"name": "date", "type": "date", "prompt": "Which date? (YYYY-MM-DD)"}],
})
```

## Templates

Responses support `{name}`, `{name_part}`, `{time}`, `{date}`, `{bot_name}`,
`{result}`, and any filled slot name. Multiple responses rotate
deterministically; variants whose placeholders cannot be filled are skipped.

## Context & memory

`ContextStore` variables live on the session and serialize with it.
`set(key, value, ttl_turns=3)` expires a variable after 3 turns — useful for
topics or one-off references. The user's name is stored without TTL.

## Policy rules

Rules run before intent handling, highest priority first:

```python
from chatbot_platform.policy import PolicyRule
api.dialogue.policy.add_rule(PolicyRule(
    "off_topic", lambda text, s, p: "lottery" in text.lower(),
    "respond", "Let us stay on topic.", priority=50))
```

## Fallback

Below `confidence_threshold` (default 0.25) the bot asks for a rephrase,
then escalates with suggestions. Tune via `ChatbotConfig`.
