"""Open-source OpenAI-compatible AI disaster assistant chat endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api_schemas import AssistantChatRequest, AssistantChatResponse
from app.services.assistant_service import generate_assistant_reply


router = APIRouter(prefix="/assistant", tags=["AI Assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
def chat_with_assistant(
    payload: AssistantChatRequest,
    db: Session = Depends(get_db),
) -> AssistantChatResponse:
    """Answer disaster analytics questions grounded in PostgreSQL data and live alerts."""
    return generate_assistant_reply(db=db, req=payload)
