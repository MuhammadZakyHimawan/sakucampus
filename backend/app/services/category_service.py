from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.categories import EXPENSE_CATEGORIES, categories_for_type
from app.models import Budget, ExpenseCategory, Transaction
from app.schemas.expense_category import ExpenseCategoryOut
from app.services.errors import ConflictError, ResourceNotFoundError, ValidationDomainError

_DEFAULT_CATEGORIES = tuple(EXPENSE_CATEGORIES)


def list_categories(db: Session, user_id: uuid.UUID) -> list[ExpenseCategoryOut]:
    custom_rows = db.scalars(
        select(ExpenseCategory)
        .where(ExpenseCategory.user_id == user_id)
        .order_by(ExpenseCategory.name.asc())
    ).all()
    items = [
        ExpenseCategoryOut(id=None, name=name, is_default=True)
        for name in _DEFAULT_CATEGORIES
        if not any(row.name == name for row in custom_rows)
    ]
    items.extend(
        ExpenseCategoryOut(id=row.id, name=row.name, is_default=False) for row in custom_rows
    )
    return items


def is_allowed_expense_category(db: Session, user_id: uuid.UUID, category: str) -> bool:
    if category in _DEFAULT_CATEGORIES:
        return True
    return (
        db.scalar(
            select(ExpenseCategory.id).where(
                ExpenseCategory.user_id == user_id,
                ExpenseCategory.name == category,
            )
        )
        is not None
    )


def validate_transaction_category(
    db: Session,
    user_id: uuid.UUID,
    transaction_type: str,
    category: str,
) -> None:
    if transaction_type == "expense":
        if not is_allowed_expense_category(db, user_id, category):
            raise ValidationDomainError(f"Kategori pengeluaran {category} belum terdaftar")
        return
    if category not in categories_for_type(transaction_type):
        raise ValidationDomainError("Kategori tidak sesuai dengan jenis transaksi")


def create_category(
    db: Session,
    user_id: uuid.UUID,
    name: str,
) -> ExpenseCategoryOut:
    normalized = name.strip()
    if normalized in _DEFAULT_CATEGORIES:
        raise ConflictError("Kategori bawaan tidak perlu ditambahkan")
    row = ExpenseCategory(user_id=user_id, name=normalized)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Kategori dengan nama tersebut sudah ada") from exc
    db.refresh(row)
    return ExpenseCategoryOut(id=row.id, name=row.name, is_default=False)


def delete_category(db: Session, user_id: uuid.UUID, category_id: uuid.UUID) -> None:
    row = db.scalar(
        select(ExpenseCategory).where(
            ExpenseCategory.id == category_id,
            ExpenseCategory.user_id == user_id,
        )
    )
    if row is None:
        raise ResourceNotFoundError("Kategori tidak ditemukan")

    tx_usage = db.scalar(
        select(func.count(Transaction.id)).where(
            Transaction.user_id == user_id,
            Transaction.category == row.name,
        )
    )
    budget_usage = db.scalar(
        select(func.count(Budget.id)).where(
            Budget.user_id == user_id,
            Budget.category == row.name,
        )
    )
    if tx_usage or budget_usage:
        raise ConflictError("Kategori masih digunakan oleh transaksi atau anggaran")

    db.delete(row)
    db.commit()
