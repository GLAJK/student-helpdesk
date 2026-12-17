from enum import StrEnum


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class Role(StrEnum):
    """Who is speaking in a conversation with the model."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class DocumentType(StrEnum):
    """The only kinds of file we accept (an allowlist). Anything not here is refused."""

    PDF = "pdf"
    TXT = "txt"
    MD = "md"
