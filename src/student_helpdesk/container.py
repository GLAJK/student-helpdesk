"""The composition root: the ONE place that builds the long-lived objects and wires them together.

The API's lifespan and the command line both call `build_components`, so they always agree on
where files live, which model is used and which prompt is loaded.
"""

from dataclasses import dataclass

from student_helpdesk.core.config import Settings
from student_helpdesk.prompts.loader import Prompt, load_prompt
from student_helpdesk.providers.llm import LLMProvider, OpenAICompatibleLLM
from student_helpdesk.storage.files import FileStore
from student_helpdesk.storage.registry import DocumentRegistry


@dataclass(frozen=True)
class Components:
    files: FileStore
    registry: DocumentRegistry
    llm: LLMProvider
    ask_prompt: Prompt


def build_components(settings: Settings, llm: LLMProvider | None = None) -> Components:
    """Make everything once. A missing prompt version fails here, at startup, not on a request."""
    return Components(
        files=FileStore(settings.UPLOAD_DIR, settings.max_upload_bytes),
        registry=DocumentRegistry(settings.UPLOAD_DIR / "index.json"),
        llm=llm or OpenAICompatibleLLM(settings),
        ask_prompt=load_prompt("ask", settings.ASK_PROMPT_VERSION),
    )
