"""Exception hierarchy for the Chatbot Dialogue Platform."""
class ChatbotError(Exception):
    """Base error."""
class ValidationError(ChatbotError):
    """Invalid input, definition, or configuration."""
class SessionNotFoundError(ChatbotError):
    """Referenced session does not exist."""
class IntentNotFoundError(ChatbotError):
    """Referenced intent does not exist."""
class TemplateError(ChatbotError):
    """Template rendering failure."""
class PersistenceError(ChatbotError):
    """Storage read/write failure."""
class TrainingError(ChatbotError):
    """Training / evaluation failure."""
class SlotValidationError(ValidationError):
    """A slot value failed validation."""
