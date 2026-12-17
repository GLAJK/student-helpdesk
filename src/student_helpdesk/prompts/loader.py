from dataclasses import dataclass
from pathlib import Path
from string import Template

from student_helpdesk.core.enums import Role

PROMPTS_DIR = Path(__file__).parent


@dataclass(frozen=True)
class Prompt:
    name: str
    version: str
    rules: Template  # the system message
    question: Template  # the user message; blanks look like $documents and $question

    def messages(self, **values: str) -> list[dict]:
        """A blank left unfilled raises KeyError: a silent gap would be a silent bug."""
        return [
            {"role": Role.SYSTEM.value, "content": self.rules.substitute(values)},
            {"role": Role.USER.value, "content": self.question.substitute(values)},
        ]


def load_prompt(name: str, version: str) -> Prompt:
    """Read a prompt's files once, at startup. A wrong version stops the app clearly."""
    folder = PROMPTS_DIR / name / version
    if not folder.is_dir():
        raise FileNotFoundError(f"There is no prompt folder prompts/{name}/{version}")
    return Prompt(
        name=name,
        version=version,
        rules=Template((folder / "rules.md").read_text(encoding="utf-8").strip()),
        question=Template((folder / "question.md").read_text(encoding="utf-8").strip()),
    )
