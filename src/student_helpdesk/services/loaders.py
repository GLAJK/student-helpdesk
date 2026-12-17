"""Turn a stored file into blocks of text, each remembering its page or section."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from student_helpdesk.core.enums import DocumentType
from student_helpdesk.core.errors import UnsupportedFileError

TXT_HEADING = re.compile(
    r"^[A-Z][A-Z ,&\-]{2,60}$"
)  # plain text: a short line in capitals is a heading


@dataclass(frozen=True)
class TextBlock:
    text: str
    page: int | None = None  # PDF only, from 1
    section: str | None = None  # the heading the text sits under


def load_pdf(path: Path, max_pages: int) -> list[TextBlock]:
    """One block per page. Only this file knows we use PyMuPDF."""
    try:
        with pymupdf.open(path) as pdf:
            if pdf.needs_pass:
                raise UnsupportedFileError("Password-protected PDFs are not accepted.")
            if pdf.page_count > max_pages:
                raise UnsupportedFileError(
                    f"The PDF has {pdf.page_count} pages; the limit is {max_pages}."
                )
            return [TextBlock(text=page.get_text(), page=n) for n, page in enumerate(pdf, start=1)]
    except UnsupportedFileError:
        raise
    except Exception as error:  # a corrupt PDF that starts with %PDF- but is broken inside
        raise UnsupportedFileError("This PDF could not be opened. It may be damaged.") from error


def _split_by_headings(
    text: str, is_heading: Callable[[str], bool], heading_name: Callable[[str], str]
) -> list[TextBlock]:
    blocks, section, lines = [], None, []
    for line in text.splitlines():
        stripped = line.strip()
        if is_heading(stripped):
            if lines:
                blocks.append(TextBlock(text="\n".join(lines), section=section))
                lines = []
            section = heading_name(stripped)
        lines.append(line)  # the heading line stays in its block, so every chunk knows its topic
    if lines:
        blocks.append(TextBlock(text="\n".join(lines), section=section))
    return blocks


def load_markdown(path: Path) -> list[TextBlock]:
    return _split_by_headings(
        path.read_text(encoding="utf-8"),
        lambda line: line.startswith("#"),
        lambda line: line.lstrip("#").strip(),
    )


def load_text(path: Path) -> list[TextBlock]:
    return _split_by_headings(
        path.read_text(encoding="utf-8"),
        lambda line: bool(TXT_HEADING.match(line)),
        lambda line: line.title(),
    )


def load_document(path: Path, doc_type: DocumentType, max_pages: int) -> list[TextBlock]:
    if doc_type is DocumentType.PDF:
        return load_pdf(path, max_pages)
    if doc_type is DocumentType.MD:
        return load_markdown(path)
    return load_text(path)
