from dataclasses import dataclass
from typing import Protocol

from openai import OpenAI, OpenAIError

from student_helpdesk.core.config import Settings
from student_helpdesk.core.errors import UnavailableError
from student_helpdesk.core.logging import get_logger

logger = get_logger(__name__)


class LLMError(UnavailableError):
    """The language model could not give us an answer."""


@dataclass(frozen=True)
class LLMReply:
    text: str
    tokens_in: int
    tokens_out: int


class LLMProvider(Protocol):
    """What the services need from any model. A fake one in the tests has the same shape."""

    def chat(self, messages: list[dict]) -> LLMReply: ...


class OpenAICompatibleLLM:
    """One class, one client, one timeout. Gemini, Groq or Ollama: only .env changes."""

    def __init__(self, settings: Settings):
        self.model = settings.LLM_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        self.client = OpenAI(
            base_url=settings.LLM_BASE_URL,
            api_key=settings.LLM_API_KEY.get_secret_value(),
            timeout=settings.LLM_TIMEOUT_SECONDS,  # the most one try may take
            max_retries=settings.LLM_MAX_RETRIES,  # our choice, not the SDK's hidden default
        )

    def chat(self, messages: list[dict]) -> LLMReply:
        try:
            response = self.client.chat.completions.create(
                model=self.model, messages=messages, temperature=self.temperature
            )
        except OpenAIError as error:
            logger.error("llm_call_failed", error_type=type(error).__name__)
            raise LLMError(
                "The assistant is not available right now. Please try again later."
            ) from error
        usage = response.usage
        reply = LLMReply(
            text=response.choices[0].message.content or "",
            tokens_in=usage.prompt_tokens if usage else 0,
            tokens_out=usage.completion_tokens if usage else 0,
        )
        logger.info(
            "llm_call_done",
            model=self.model,
            tokens_in=reply.tokens_in,
            tokens_out=reply.tokens_out,
        )
        return reply
