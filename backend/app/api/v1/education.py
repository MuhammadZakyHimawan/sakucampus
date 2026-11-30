from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_admin_user, get_current_user
from app.database import get_db
from app.models import User
from app.schemas.education import (
    EducationArticleCreate,
    EducationArticleOut,
    EducationArticleUpdate,
)
from app.services import education_service
from app.services.errors import ValidationDomainError

router = APIRouter(prefix="/education", tags=["education"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(get_admin_user)]


@router.get("/articles", response_model=list[EducationArticleOut])
def list_articles(
    db: DbSession,
    _current_user: CurrentUser,
    tag: str | None = None,
    search: str | None = None,
) -> list[EducationArticleOut]:
    items = education_service.list_published(db, tag=tag, search=search)
    return [EducationArticleOut.model_validate(item) for item in items]


@router.get("/admin/articles", response_model=list[EducationArticleOut])
def admin_list_articles(db: DbSession, _admin: AdminUser) -> list[EducationArticleOut]:
    items = education_service.list_all(db)
    return [EducationArticleOut.model_validate(item) for item in items]


@router.post(
    "/admin/articles",
    response_model=EducationArticleOut,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_article(
    payload: EducationArticleCreate,
    db: DbSession,
    admin: AdminUser,
) -> EducationArticleOut:
    item = education_service.create_article(db, admin.id, payload)
    return EducationArticleOut.model_validate(item)


@router.patch("/admin/articles/{article_id}", response_model=EducationArticleOut)
def admin_update_article(
    article_id: uuid.UUID,
    payload: EducationArticleUpdate,
    db: DbSession,
    _admin: AdminUser,
) -> EducationArticleOut:
    try:
        item = education_service.update_article(db, article_id, payload)
    except ValidationDomainError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return EducationArticleOut.model_validate(item)


@router.delete("/admin/articles/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_article(
    article_id: uuid.UUID,
    db: DbSession,
    _admin: AdminUser,
) -> Response:
    try:
        education_service.delete_article(db, article_id)
    except ValidationDomainError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
