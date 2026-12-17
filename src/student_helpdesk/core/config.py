from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from student_helpdesk import __version__
from student_helpdesk.core.enums import LogLevel

# The project folder (the one that holds .env), found from this file's place
BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Every setting, read from .env and checked ONCE when the app starts."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", extra="ignore", validate_default=True
    )

    APP_NAME: str = "Delta University Student Helpdesk"
    APP_VERSION: str = __version__
    LOG_LEVEL: LogLevel = LogLevel.INFO
    LOG_JSON: bool = False

    # The LLM. No defaults for these three: the app refuses to start without them.
    LLM_BASE_URL: str
    LLM_API_KEY: SecretStr  # SecretStr: printing the settings never shows the key
    LLM_MODEL: str
    LLM_TIMEOUT_SECONDS: float = Field(default=30, gt=0)  # one provider, one explicit timeout
    LLM_MAX_RETRIES: int = Field(default=1, ge=0, le=3)
    LLM_TEMPERATURE: float = Field(default=0, ge=0, le=2)

    # /ask: how much document text we may put in one prompt
    ASK_CONTEXT_CHARS: int = Field(default=12000, ge=1000)
    ASK_PROMPT_VERSION: str = "v1"

    # Uploads
    UPLOAD_DIR: Path = BASE_DIR / "data" / "uploads"
    MAX_UPLOAD_MB: int = Field(default=5, gt=0, le=50)
    MAX_PDF_PAGES: int = Field(default=50, gt=0)

    # Chunking: piece size, and how much of the previous piece each piece repeats
    CHUNK_SIZE: int = Field(default=800, ge=200, le=4000)
    CHUNK_OVERLAP: int = Field(default=120, ge=0)

    @model_validator(mode="after")
    def check_overlap(self) -> "Settings":
        if self.CHUNK_OVERLAP >= self.CHUNK_SIZE // 2:
            raise ValueError("CHUNK_OVERLAP must be less than half of CHUNK_SIZE")
        return self

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


def format_config_error(error: ValidationError) -> str:
    """Name each bad setting and the problem, never the value: values may be secrets."""
    problems = [
        f"  {(p['loc'][0] if p['loc'] else 'settings')}: {p['msg']}" for p in error.errors()
    ]
    return "Configuration error. Check your .env file:\n" + "\n".join(problems)
