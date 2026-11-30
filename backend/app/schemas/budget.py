from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated, Self

from pydantic import AliasChoices, Field, StringConstraints, model_validator

from app.schemas.base import CamelModel

CategoryName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


class BudgetPayload(CamelModel):
    category: CategoryName
    limit: int = Field(gt=0)
    period_start: date
    period_end: date

    @model_validator(mode="after")
    def validate_period(self) -> Self:
        if self.period_end < self.period_start:
            raise ValueError("Tanggal selesai tidak boleh sebelum tanggal mulai")
        return self


class BudgetCreate(BudgetPayload):
    pass


class BudgetUpdate(CamelModel):
    category: CategoryName | None = None
    limit: int | None = Field(default=None, gt=0)
    period_start: date | None = None
    period_end: date | None = None

    @model_validator(mode="after")
    def validate_period(self) -> Self:
        if (
            self.period_start is not None
            and self.period_end is not None
            and self.period_end < self.period_start
        ):
            raise ValueError("Tanggal selesai tidak boleh sebelum tanggal mulai")
        return self


class BudgetOut(CamelModel):
    id: uuid.UUID
    category: str
    limit: int = Field(
        validation_alias=AliasChoices("limit", "limit_amount"),
        serialization_alias="limit",
    )
    period_start: date
    period_end: date
