from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from database import get_db
from models import ChatHistory
from schemas import ChatMessageOut, ChatRequest, ChatResponse
from services.ai_service import get_chat_history, handle_chat_query

router = APIRouter(prefix="/api/chat", tags=["AI Assistant"])


@router.post("", response_model=ChatResponse)
def ask_financial_assistant(payload: ChatRequest, db: Session = Depends(get_db)):
    """Send a natural-language financial question grounded in the user's transaction history."""
    return handle_chat_query(payload.message, db)


@router.get("/history", response_model=List[ChatMessageOut])
def read_chat_history(db: Session = Depends(get_db)):
    """Return persisted chat messages in chronological order."""
    return get_chat_history(db)


@router.delete("/history", status_code=status.HTTP_204_NO_CONTENT)
def clear_chat_history(db: Session = Depends(get_db)):
    """Clear stored chat history."""
    db.query(ChatHistory).delete()
    db.commit()
