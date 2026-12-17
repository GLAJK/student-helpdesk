"""The shape of every request and response. These classes ARE the API's contract (RFC §7)."""

from pydantic import BaseModel, Field

from student_helpdesk.core.enums import DocumentType

DOCUMENT_ID_PATTERN = r"^[0-9a-f]{32}$"


class HealthOut(BaseModel):
    status: str
    app: str
    version: str


class AskIn(BaseModel):
    question: str = Field(
        min_length=3, max_length=500, examples=["When is the last day to drop a course?"]
    )


class AskOut(BaseModel):
    question: str
    answer: str
    documents_used: list[str]


class DocumentOut(BaseModel):
    """What staff see. The name on disk is never sent back."""

    id: str
    name: str
    type: DocumentType
    size_bytes: int
    pages: int | None
    chunks: int
    warnings: list[str]
    uploaded_at: str


class ChunkOut(BaseModel):
    index: int
    text: str
    characters: int
    page: int | None
    section: str | None


class ErrorDetail(BaseModel):
    field: str
    problem: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = []


class ErrorResponse(BaseModel):
    """Every error from every endpoint has this one shape."""

    error: ErrorBody


INVALID_INPUT = {422: {"model": ErrorResponse, "description": "Some fields are missing or invalid"}}
