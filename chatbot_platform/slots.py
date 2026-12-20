"""Slot definitions, validation, and slot-filling state."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from .errors import SlotValidationError
from .entities import extract_entities, extract_name

@dataclass
class SlotDefinition:
    name: str
    type: str = "text"  # text|number|email|date|choice|name
    prompt: str = ""
    choices: list = field(default_factory=list)
    required: bool = True
    def __post_init__(self):
        if not self.prompt: self.prompt = f"What is the {self.name.replace('_',' ')}?"
    def to_dict(self): return {"name":self.name,"type":self.type,"prompt":self.prompt,"choices":self.choices,"required":self.required}

DEFAULT_SLOTS = {
    "name": SlotDefinition("name", "name", "What should I call you?"),
    "reminder": SlotDefinition("reminder", "text", "What should I remind you about?"),
    "email": SlotDefinition("email", "email", "What is your email address?"),
    "date": SlotDefinition("date", "date", "What date? (YYYY-MM-DD)"),
    "topic": SlotDefinition("topic", "text", "What topic?"),
    "amount": SlotDefinition("amount", "number", "What amount?"),
}

def get_slot_definition(name) -> SlotDefinition:
    if isinstance(name, dict):
        return SlotDefinition(**{k:v for k,v in name.items() if k in SlotDefinition.__dataclass_fields__})
    return DEFAULT_SLOTS.get(name, SlotDefinition(name))

def validate_slot_value(definition: SlotDefinition, raw: str):
    raw = (raw or "").strip()
    if not raw: raise SlotValidationError(f"{definition.name} must not be empty")
    t = definition.type
    if t == "number":
        m = re.search(r"-?\d+(?:\.\d+)?", raw)
        if not m: raise SlotValidationError(f"{definition.name} must be a number")
        v = float(m.group()); return int(v) if v.is_integer() else v
    if t == "email":
        ents = [e for e in extract_entities(raw) if e.type == "email"]
        if not ents: raise SlotValidationError("invalid email address")
        return ents[0].value.lower()
    if t == "date":
        ents = [e for e in extract_entities(raw) if e.type == "date"]
        if not ents: raise SlotValidationError("invalid date, use YYYY-MM-DD")
        return ents[0].value
    if t == "choice":
        low = raw.lower()
        for c in definition.choices:
            if c.lower() == low or c.lower() in low: return c
        raise SlotValidationError(f"{definition.name} must be one of: {', '.join(definition.choices)}")
    if t == "name":
        name = extract_name(raw) or (raw.title() if re.fullmatch(r"[A-Za-z][A-Za-z\-']+(?:\s+[A-Za-z][A-Za-z\-']+)?", raw) else None)
        if not name: raise SlotValidationError("could not read a name from that")
        return name
    return raw

def extract_slot_from_text(definition: SlotDefinition, text: str):
    """Try to pull a slot value out of a free-form utterance; None if absent."""
    try:
        if definition.type == "name":
            return extract_name(text)
        if definition.type in ("email", "date", "number"):
            return validate_slot_value(definition, text)
        if definition.type == "text" and definition.name == "reminder":
            m = re.search(r"remind me (?:to\s+)?(.+)", text or "", re.I)
            if m and len(m.group(1).strip()) > 2: return m.group(1).strip(" .")
            return None
    except SlotValidationError:
        return None
    return None

class SlotFiller:
    def __init__(self, definitions):
        self.definitions = [get_slot_definition(d) for d in definitions]
        self.values: dict = {}
    @property
    def pending(self): return [d for d in self.definitions if d.name not in self.values]
    @property
    def complete(self): return not self.pending
    def next_prompt(self):
        p = self.pending
        return p[0].prompt if p else None
    def fill_from_text(self, text: str) -> list[str]:
        filled = []
        for d in list(self.pending):
            v = extract_slot_from_text(d, text)
            if v is not None:
                self.values[d.name] = v; filled.append(d.name)
        return filled
    def fill_next(self, text: str):
        """Treat the whole utterance as the answer to the next pending slot."""
        p = self.pending
        if not p: return None
        d = p[0]
        self.values[d.name] = validate_slot_value(d, text)
        return d.name
