from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agent.gemini_agent import run_chat_turn
from app.db.session import get_db
from app.models import ChatSession
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Run one turn of the Gemini-powered food ordering assistant."""
    return run_chat_turn(db, payload)


@router.delete("/{session_id}")
def reset_chat_session(
    session_id: str,
    db: Session = Depends(get_db),
) -> dict:
    """Reset the Gemini conversation state (keeps restaurants/dishes untouched)."""
    sess = db.get(ChatSession, session_id)
    if sess is not None:
        sess.last_interaction_id = None
        sess.pending_order_id = None
        sess.pending_high_value_ack = False
        db.commit()
    return {"session_id": session_id, "reset": True}
