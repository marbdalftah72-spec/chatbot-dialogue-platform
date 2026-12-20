"""Chatbot Dialogue Platform — a dependency-free dialogue engine.

Subsystems: normalization, tokenization, entity extraction, Naive Bayes
intent classification, sentiment, language detection, slot filling,
dialogue state management, policy rules, templates, fallback escalation,
sessions/context, analytics, reporting, persistence, training/evaluation,
an API-like facade, and a CLI.
"""
from .api import ChatbotAPI, VERSION
from .config import ChatbotConfig
from .models import Entity, IntentDefinition, IntentPrediction, Message, Response, Session, Turn
from .intents import IntentClassifier, default_intents
from .dialogue import DialogueManager
from .pipeline import NLUPipeline, PipelineResult
from .errors import (ChatbotError, ValidationError, SessionNotFoundError,
                     IntentNotFoundError, TemplateError, PersistenceError,
                     TrainingError, SlotValidationError)

__version__ = VERSION
__all__ = ["ChatbotAPI", "ChatbotConfig", "IntentClassifier", "default_intents",
           "DialogueManager", "NLUPipeline", "PipelineResult", "Entity",
           "IntentDefinition", "IntentPrediction", "Message", "Response",
           "Session", "Turn", "ChatbotError", "ValidationError",
           "SessionNotFoundError", "IntentNotFoundError", "TemplateError",
           "PersistenceError", "TrainingError", "SlotValidationError", "__version__"]
