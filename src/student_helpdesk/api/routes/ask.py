from fastapi import APIRouter

from student_helpdesk.api.deps import AskServiceDep
from student_helpdesk.api.schemas import INVALID_INPUT, AskIn, AskOut, ErrorResponse

router = APIRouter(tags=["ask"], responses=INVALID_INPUT)


@router.post(
    "/ask",
    responses={503: {"model": ErrorResponse, "description": "The language model is not answering"}},
)
def ask(body: AskIn, service: AskServiceDep) -> AskOut:
    """Answer a student's question from the uploaded documents, or say honestly it isn't there."""
    answer = service.ask(body.question)
    return AskOut(question=body.question, answer=answer.text, documents_used=answer.documents_used)
