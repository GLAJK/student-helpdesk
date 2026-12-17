from dataclasses import dataclass

from student_helpdesk.core.config import Settings
from student_helpdesk.core.logging import get_logger
from student_helpdesk.prompts.loader import Prompt
from student_helpdesk.providers.llm import LLMProvider
from student_helpdesk.storage.registry import DocumentRegistry

logger = get_logger(__name__)


@dataclass(frozen=True)
class Answer:
    text: str
    documents_used: list[str]
    tokens_in: int
    tokens_out: int


class AskService:
    """The simple baseline (S1's attempt 3, made safe): as many chunks as fit, then ask.

    There is no search yet, so with many documents the right chunk may not fit (RFC non-goal).
    """

    def __init__(
        self, llm: LLMProvider, prompt: Prompt, registry: DocumentRegistry, settings: Settings
    ):
        self.llm, self.prompt, self.registry, self.settings = llm, prompt, registry, settings

    def ask(self, question: str) -> Answer:
        parts, used, budget = [], [], self.settings.ASK_CONTEXT_CHARS
        for document in self.registry.all():
            for chunk in document.chunks:
                if len(chunk.text) > budget:
                    break
                budget -= len(chunk.text)
                where = (
                    f", page {chunk.page}"
                    if chunk.page
                    else (f", {chunk.section}" if chunk.section else "")
                )
                parts.append(f"[{document.name}{where}]\n{chunk.text}")
                if document.name not in used:
                    used.append(document.name)
        documents = "\n\n".join(parts) or "(no documents uploaded)"
        reply = self.llm.chat(self.prompt.messages(documents=documents, question=question))
        logger.info(
            "question_answered",
            documents_used=len(used),
            tokens_in=reply.tokens_in,
            tokens_out=reply.tokens_out,
        )
        return Answer(reply.text.strip(), used, reply.tokens_in, reply.tokens_out)
