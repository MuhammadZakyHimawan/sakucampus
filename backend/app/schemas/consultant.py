from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.schemas.base import CamelModel

ChatText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
]


class ConsultantTurn(CamelModel):
    role: Literal["user", "assistant"]
    content: ChatText


class ConsultantChatRequest(CamelModel):
    message: ChatText
    history: list[ConsultantTurn] = Field(default_factory=list, max_length=6)


class ConsultantChatResponse(CamelModel):
    answer: str
    mode: Literal["gemini", "fallback"]
    model_name: str
    fallback_reason: str | None = None
