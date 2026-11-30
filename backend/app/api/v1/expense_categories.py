from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.schemas.expense_category import ExpenseCategoryCreate, ExpenseCategoryOut
from app.services import category_service
from app.services.errors import ConflictError, ResourceNotFoundError

router = APIRouter(prefix="/expense-categories", tags=["expense-categories"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("", response_model=list[ExpenseCategoryOut])
def list_expense_categories(db: DbSession, current_user: CurrentUser) -> list[ExpenseCategoryOut]:
    return category_service.list_categories(db, current_user.id)


@router.post(
    "",
    response_model=ExpenseCategoryOut,
    status_code=status.HTTP_201_CREATED,
)
def create_expense_category(
    payload: ExpenseCategoryCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> ExpenseCategoryOut:
    try:
        return category_service.create_category(db, current_user.id, payload.name)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense_category(
    category_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    try:
        category_service.delete_category(db, current_user.id, category_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
