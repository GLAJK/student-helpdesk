import json
import threading
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from student_helpdesk.core.enums import DocumentType


@dataclass
class ChunkRecord:
    position: int
    text: str
    page: int | None
    section: str | None


@dataclass
class DocumentRecord:
    id: str  # 32 hex characters
    name: str  # a clean name to SHOW; never a path
    type: DocumentType
    stored_as: str
    size_bytes: int
    sha256: str
    pages: int | None
    warnings: list[str]
    uploaded_at: str
    chunks: list[ChunkRecord] = field(default_factory=list)


class DocumentRegistry:
    """The list of documents we hold, kept in one JSON file next to the uploads.

    Deliberately simple (RFC non-goal: no database yet). Only this class knows it is a JSON file,
    so a database can replace it later without touching a service.
    """

    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        self._documents: dict[str, DocumentRecord] = {}
        if path.exists():
            for raw in json.loads(path.read_text(encoding="utf-8")):
                raw["type"] = DocumentType(raw["type"])
                raw["chunks"] = [ChunkRecord(**c) for c in raw["chunks"]]
                record = DocumentRecord(**raw)
                self._documents[record.id] = record

    def _save(self) -> None:
        data = [asdict(d) for d in self._documents.values()]
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, ensure_ascii=False, default=str), encoding="utf-8")
        temporary.replace(self.path)  # swap in one step: a crash never leaves half a file

    def add(self, record: DocumentRecord) -> None:
        with self._lock:
            self._documents[record.id] = record
            self._save()

    def get(self, document_id: str) -> DocumentRecord | None:
        return self._documents.get(document_id)

    def get_by_sha256(self, sha256: str) -> DocumentRecord | None:
        return next((d for d in self._documents.values() if d.sha256 == sha256), None)

    def all(self) -> list[DocumentRecord]:
        return sorted(self._documents.values(), key=lambda d: d.uploaded_at)


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
