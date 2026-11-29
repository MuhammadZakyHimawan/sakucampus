from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.modules.gemini.consultant import answer_consultation
from app.schemas.consultant import ConsultantChatRequest, ConsultantChatResponse

router = APIRouter(prefix="/consultant", tags=["consultant"])


@router.post("/chat", response_model=ConsultantChatResponse)
async def chat_with_consultant(
    payload: ConsultantChatRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ConsultantChatResponse:
    return await answer_consultation(
        db,
        current_user,
        payload.message,
        payload.history,
    )
