"""Validation of intents, datasets, messages, and configs."""
from __future__ import annotations
import re
from .errors import ValidationError
from .models import IntentDefinition

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")

def validate_intent_name(name: str) -> str:
    if not name or not _NAME_RE.match(name):
        raise ValidationError(f"invalid intent name: {name!r} (use lowercase letters, digits, underscores)")
    return name

def validate_intent_definition(d: IntentDefinition) -> IntentDefinition:
    validate_intent_name(d.name)
    if not d.examples: raise ValidationError(f"intent {d.name} needs at least one example")
    if any(not str(e).strip() for e in d.examples): raise ValidationError(f"intent {d.name} has an empty example")
    if not d.responses: raise ValidationError(f"intent {d.name} needs at least one response")
    return d

def validate_dataset(definitions) -> list:
    seen, errors = set(), []
    for d in definitions:
        try:
            validate_intent_definition(d)
            if d.name in seen: errors.append(f"duplicate intent: {d.name}")
            seen.add(d.name)
        except ValidationError as e:
            errors.append(str(e))
    return errors

def validate_message(text, max_length: int = 2000) -> str:
    if text is None: raise ValidationError("message must not be None")
    text = str(text)
    if len(text) > max_length: raise ValidationError(f"message exceeds {max_length} characters")
    return text

def dataset_report(definitions) -> dict:
    errors = validate_dataset(definitions)
    return {
        "intents": len(definitions),
        "examples": sum(len(d.examples) for d in definitions),
        "responses": sum(len(d.responses) for d in definitions),
        "errors": errors,
        "valid": not errors,
        "per_intent": {d.name: {"examples": len(d.examples), "responses": len(d.responses), "slots": list(d.required_slots)} for d in definitions},
    }
