"""Checks for uploaded files. Everything about an upload comes from outside: trust nothing."""

import re
from pathlib import Path, PurePosixPath

from student_helpdesk.core.enums import DocumentType
from student_helpdesk.core.errors import EmptyDocumentError, UnsupportedFileError

UNSAFE_CHARACTERS = re.compile(
    r"[^\w.\- ]"
)  # letters (any language), digits, dot, dash, underscore, space
MAX_NAME_LENGTH = 100
PDF_MAGIC = b"%PDF-"  # the first five bytes of every real PDF


def safe_display_name(filename: str | None) -> str:
    """A clean name to SHOW people. It is never used as a path on disk."""
    # "../../etc/passwd" and "C:\\x\\y.txt" become "passwd" and "y.txt"
    name = PurePosixPath((filename or "").replace("\\", "/")).name
    name = UNSAFE_CHARACTERS.sub("_", name).strip(" .")
    return name[:MAX_NAME_LENGTH] or "document"


def detect_type(name: str) -> DocumentType:
    """The extension must be on the allowlist."""
    extension = Path(name).suffix.lower().lstrip(".")
    try:
        return DocumentType(extension)
    except ValueError:
        allowed = ", ".join(t.value.upper() for t in DocumentType)
        raise UnsupportedFileError(f"Only {allowed} files are accepted.") from None


def check_content(path: Path, doc_type: DocumentType) -> None:
    """The name is only a claim. Look at the first bytes to see what the file really is."""
    with path.open("rb") as file:
        start = file.read(1024)
    if not start:
        raise EmptyDocumentError("The file is empty.")

    if doc_type is DocumentType.PDF:
        if not start.startswith(PDF_MAGIC):
            raise UnsupportedFileError("This file is named .pdf, but it is not a PDF.")
        return

    data = path.read_bytes()
    if b"\x00" in data:  # a zero byte means a binary file (an .exe renamed to .txt)
        raise UnsupportedFileError(
            f"This file is named .{doc_type.value}, but it is not a text file."
        )
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise UnsupportedFileError("Text files must be saved as UTF-8.") from None
