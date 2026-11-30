from __future__ import annotations

import uuid
from typing import Annotated

from pydantic import StringConstraints

from app.schemas.base import CamelModel

CategoryNameInput = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


class ExpenseCategoryCreate(CamelModel):
    name: CategoryNameInput


class ExpenseCategoryOut(CamelModel):
    id: uuid.UUID | None = None
    name: str
    is_default: bool
