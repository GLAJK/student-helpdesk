from typing import Annotated

from fastapi import APIRouter, Path, Response, UploadFile, status

from student_helpdesk.api.deps import IngestionServiceDep
from student_helpdesk.api.schemas import (
    DOCUMENT_ID_PATTERN,
    INVALID_INPUT,
    ChunkOut,
    DocumentOut,
    ErrorResponse,
)
from student_helpdesk.storage.registry import DocumentRecord

router = APIRouter(prefix="/documents", tags=["documents"], responses=INVALID_INPUT)

DocumentId = Annotated[
    str, Path(pattern=DOCUMENT_ID_PATTERN, description="The id from POST /documents")
]
FILE_ERRORS = {
    413: {"model": ErrorResponse, "description": "The file is too big"},
    415: {
        "model": ErrorResponse,
        "description": "Not a PDF, TXT or MD file, or the content doesn't match its name",
    },
}


def to_out(d: DocumentRecord) -> DocumentOut:
    return DocumentOut(
        id=d.id,
        name=d.name,
        type=d.type,
        size_bytes=d.size_bytes,
        pages=d.pages,
        chunks=len(d.chunks),
        warnings=d.warnings,
        uploaded_at=d.uploaded_at,
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={200: {"description": "We already had this file"}, **FILE_ERRORS},
)
def upload_document(
    file: UploadFile, response: Response, service: IngestionServiceDep
) -> DocumentOut:
    """Upload a document (PDF, TXT or MD). It is checked, read, cleaned, cut into chunks and saved.

    Uploading the same file again returns the document we already have (200), never a copy.
    """
    record, created = service.ingest(file.filename, file.file)
    if not created:
        response.status_code = status.HTTP_200_OK
    return to_out(record)


@router.get("")
def list_documents(service: IngestionServiceDep) -> list[DocumentOut]:
    return [to_out(d) for d in service.list_documents()]


@router.get(
    "/{document_id}/chunks",
    responses={404: {"model": ErrorResponse, "description": "No such document"}},
)
def get_chunks(document_id: DocumentId, service: IngestionServiceDep) -> list[ChunkOut]:
    return [
        ChunkOut(
            index=c.position, text=c.text, characters=len(c.text), page=c.page, section=c.section
        )
        for c in service.get_chunks(document_id)
    ]
