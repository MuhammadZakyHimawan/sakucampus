from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.core.categories import TransactionType, is_valid_category


class GeminiVerification(BaseModel):
    intent: Literal["transaction", "consultation", "unclear"]
    type: TransactionType | None = None
    category: str | None = None
    suggested_amount: int | None = Field(default=None, ge=1)
    description: str | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    reason: str = ""

    @model_validator(mode="after")
    def validate_transaction_fields(self) -> GeminiVerification:
        if self.type is None:
            if self.category is not None:
                raise ValueError("category requires a transaction type")
            return self
        if self.category is None or not is_valid_category(self.type, self.category):
            raise ValueError("invalid category for transaction type")
        return self
