from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints

from app.schemas.base import CamelModel

ArticleTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
]
ArticleUrl = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=2000),
]


class EducationArticleCreate(CamelModel):
    title: ArticleTitle
    link_url: ArticleUrl
    image_url: ArticleUrl | None = None
    tags: list[str] = []
    is_published: bool = False


class EducationArticleUpdate(CamelModel):
    title: ArticleTitle | None = None
    link_url: ArticleUrl | None = None
    image_url: ArticleUrl | None = None
    tags: list[str] | None = None
    is_published: bool | None = None


class EducationArticleOut(CamelModel):
    id: uuid.UUID
    title: str
    link_url: str
    image_url: str | None = None
    tags: list[str]
    is_published: bool
    published_at: datetime | None = None
    created_at: datetime
