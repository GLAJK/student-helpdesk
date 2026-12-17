import uuid
from typing import BinaryIO

from student_helpdesk.core.config import Settings
from student_helpdesk.core.errors import EmptyDocumentError, NotFoundError
from student_helpdesk.core.logging import get_logger
from student_helpdesk.services.chunking import chunk_text
from student_helpdesk.services.cleaning import clean_text, looks_broken
from student_helpdesk.services.file_checks import check_content, detect_type, safe_display_name
from student_helpdesk.services.loaders import TextBlock, load_document
from student_helpdesk.storage.files import FileStore
from student_helpdesk.storage.registry import ChunkRecord, DocumentRecord, DocumentRegistry, now_iso

logger = get_logger(__name__)


class IngestionService:
    """upload -> check name -> save -> check bytes -> load -> clean -> chunk -> register.

    Saving is size-limited and uses a random name; any failure deletes the saved file."""

    def __init__(self, files: FileStore, registry: DocumentRegistry, settings: Settings):
        self.files = files
        self.registry = registry
        self.settings = settings

    def ingest(self, filename: str | None, content: BinaryIO) -> tuple[DocumentRecord, bool]:
        """Returns (document, created). created=False: we already had exactly this file."""
        # 1. The name is only for display; the type must be on the allowlist
        name = safe_display_name(filename)
        doc_type = detect_type(name)

        # 2. Save under OUR random name; the size limit is enforced while writing
        stored = self.files.save(content, suffix=f".{doc_type.value}")
        try:
            # 3. Is it really what its name says? Then read it, clean it, cut it
            check_content(stored.path, doc_type)

            existing = self.registry.get_by_sha256(stored.sha256)
            if existing is not None:  # same bytes again: keep one copy
                self.files.delete(stored.path)
                logger.info("document_duplicate", document_id=existing.id)
                return existing, False

            blocks = load_document(stored.path, doc_type, self.settings.MAX_PDF_PAGES)
            blocks = [TextBlock(clean_text(b.text), b.page, b.section) for b in blocks]
            blocks = [b for b in blocks if b.text]
            if not blocks:
                raise EmptyDocumentError(
                    "No text could be read from this file. Scanned PDFs are not supported yet."
                )

            warnings = []
            if looks_broken("\n".join(b.text for b in blocks)):
                warnings.append(
                    "The Arabic text looks broken (letters split apart). "
                    "Check the PDF before relying on it."
                )

            # A chunk never mixes two pages or two sections: each block is cut on its own
            chunks, position = [], 0
            for block in blocks:
                for piece in chunk_text(
                    block.text, self.settings.CHUNK_SIZE, self.settings.CHUNK_OVERLAP
                ):
                    chunks.append(ChunkRecord(position, piece, block.page, block.section))
                    position += 1

            pages = max((b.page for b in blocks if b.page), default=None)
            record = DocumentRecord(
                id=uuid.uuid4().hex,
                name=name,
                type=doc_type,
                stored_as=stored.path.name,
                size_bytes=stored.size_bytes,
                sha256=stored.sha256,
                pages=pages,
                warnings=warnings,
                uploaded_at=now_iso(),
                chunks=chunks,
            )
            self.registry.add(record)
        except Exception:
            self.files.delete(stored.path)  # nothing registered, so nothing left on disk either
            raise

        # Ids and counts only. Never the text: a document can hold personal data
        logger.info(
            "document_ingested",
            document_id=record.id,
            chunks=len(chunks),
            size_bytes=record.size_bytes,
        )
        return record, True

    def list_documents(self) -> list[DocumentRecord]:
        return self.registry.all()

    def get_chunks(self, document_id: str) -> list[ChunkRecord]:
        record = self.registry.get(document_id)
        if record is None:
            raise NotFoundError(f"There is no document with id {document_id}.")
        return record.chunks
