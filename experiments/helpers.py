"""Shared by the four S1 experiments: one client (the app's provider class), the documents."""

from pathlib import Path

from student_helpdesk.core.config import get_settings
from student_helpdesk.providers.llm import OpenAICompatibleLLM

HANDBOOK = Path(__file__).resolve().parents[1] / "data" / "handbook"


def get_llm() -> OpenAICompatibleLLM:
    return OpenAICompatibleLLM(get_settings())


def read(name: str) -> str:
    return (HANDBOOK / name).read_text(encoding="utf-8")


def all_documents() -> str:
    return "\n\n=====\n\n".join(
        f"# FILE: {p.name}\n{p.read_text(encoding='utf-8')}"
        for p in sorted(HANDBOOK.glob("*"))
        if p.suffix in {".md", ".txt"}
    )


def show(title: str, question: str, reply) -> None:
    print(
        f"\n[{title}]\nQ: {question}\nA: {reply.text.strip()}\n"
        f"   ({reply.tokens_in} tokens in, {reply.tokens_out} out)"
    )
