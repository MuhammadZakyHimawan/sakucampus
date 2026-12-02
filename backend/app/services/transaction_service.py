from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.categories import TransactionSource, TransactionType
from app.models import Goal, GoalContribution, GoalWithdrawal, Transaction
from app.modules.rule_engine.service import RuleEvaluationResult, evaluate_user_finances
from app.schemas.settings import PeriodPreset
from app.schemas.transaction import TransactionCreate, TransactionUpdate
from app.services import category_service
from app.services.errors import ResourceNotFoundError, ValidationDomainError


def resolve_preset_dates(
    preset: PeriodPreset,
    reference: date | None = None,
) -> tuple[date, date]:
    end = reference or date.today()
    if preset == "month":
        start = end.replace(day=1)
        return start, end
    days = 7 if preset == "7d" else 30
    start = end - timedelta(days=days - 1)
    return start, end


def list_transactions(
    db: Session,
    user_id: uuid.UUID,
    *,
    tx_type: TransactionType | None = None,
    category: str | None = None,
    source: TransactionSource | None = None,
    search: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    preset: PeriodPreset | None = None,
) -> list[Transaction]:
    stmt = select(Transaction).where(Transaction.user_id == user_id)

    if preset is not None and start_date is None and end_date is None:
        start_date, end_date = resolve_preset_dates(preset)

    if tx_type is not None:
        stmt = stmt.where(Transaction.type == tx_type)
    if category is not None:
        stmt = stmt.where(Transaction.category == category)
    if source is not None:
        stmt = stmt.where(Transaction.source == source)
    if start_date is not None:
        stmt = stmt.where(Transaction.date >= start_date)
    if end_date is not None:
        stmt = stmt.where(Transaction.date <= end_date)
    if search is not None and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Transaction.description.ilike(pattern))

    stmt = stmt.order_by(desc(Transaction.date), desc(Transaction.created_at))
    return list(db.scalars(stmt).all())


def get_transaction(
    db: Session,
    user_id: uuid.UUID,
    transaction_id: uuid.UUID,
) -> Transaction:
    transaction = db.scalar(
        select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == user_id,
        )
    )
    if transaction is None:
        raise ResourceNotFoundError("Transaksi tidak ditemukan")
    return transaction


def create_transaction_with_evaluation(
    db: Session,
    user_id: uuid.UUID,
    payload: TransactionCreate,
    *,
    source: TransactionSource = "manual",
) -> tuple[Transaction, RuleEvaluationResult]:
    category_service.validate_transaction_category(db, user_id, payload.type, payload.category)
    transaction = Transaction(
        user_id=user_id,
        description=payload.description,
        amount=payload.amount,
        type=payload.type,
        category=payload.category,
        date=payload.date,
        source=source,
        note=payload.note,
        raw_text=payload.raw_text,
        nlp_confidence=payload.nlp_confidence,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    evaluation = evaluate_user_finances(db, user_id, persist_notifications=True)
    return transaction, evaluation


def create_transaction(
    db: Session,
    user_id: uuid.UUID,
    payload: TransactionCreate,
    *,
    source: TransactionSource = "manual",
) -> Transaction:
    transaction, _ = create_transaction_with_evaluation(db, user_id, payload, source=source)
    return transaction


def update_transaction_with_evaluation(
    db: Session,
    user_id: uuid.UUID,
    transaction_id: uuid.UUID,
    payload: TransactionUpdate,
) -> tuple[Transaction, RuleEvaluationResult]:
    transaction = get_transaction(db, user_id, transaction_id)
    updates = payload.model_dump(exclude_unset=True)

    next_type = updates.get("type", transaction.type)
    next_category = updates.get("category", transaction.category)
    category_service.validate_transaction_category(db, user_id, next_type, next_category)

    for field, value in updates.items():
        setattr(transaction, field, value)

    db.commit()
    db.refresh(transaction)

    evaluation = evaluate_user_finances(db, user_id, persist_notifications=True)
    return transaction, evaluation


def update_transaction(
    db: Session,
    user_id: uuid.UUID,
    transaction_id: uuid.UUID,
    payload: TransactionUpdate,
) -> Transaction:
    transaction, _ = update_transaction_with_evaluation(db, user_id, transaction_id, payload)
    return transaction


def delete_transaction_with_evaluation(
    db: Session,
    user_id: uuid.UUID,
    transaction_id: uuid.UUID,
) -> RuleEvaluationResult:
    transaction = get_transaction(db, user_id, transaction_id)

    if transaction.type == "savings_withdrawal":
        withdrawals = list(
            db.scalars(
                select(GoalWithdrawal).where(GoalWithdrawal.transaction_id == transaction.id)
            ).all()
        )
        for withdrawal in withdrawals:
            db.delete(withdrawal)
    elif transaction.type == "savings":
        contributions = list(
            db.scalars(
                select(GoalContribution).where(GoalContribution.transaction_id == transaction.id)
            ).all()
        )
        for contribution in contributions:
            goal = db.get(Goal, contribution.goal_id)
            if goal is not None:
                withdrawn_total = int(
                    db.scalar(
                        select(func.coalesce(func.sum(GoalWithdrawal.amount), 0)).where(
                            GoalWithdrawal.goal_id == goal.id
                        )
                    )
                    or 0
                )
                if withdrawn_total >= goal.target_amount:
                    raise ValidationDomainError(
                        f"Transaksi setoran untuk target '{goal.name}' tidak dapat dihapus "
                        "karena tabungan sudah dicairkan. Batalkan transaksi pencairan "
                        "terlebih dahulu."
                    )
            db.delete(contribution)

    db.delete(transaction)
    db.commit()
    return evaluate_user_finances(db, user_id, persist_notifications=True)


def delete_transaction(
    db: Session,
    user_id: uuid.UUID,
    transaction_id: uuid.UUID,
) -> None:
    delete_transaction_with_evaluation(db, user_id, transaction_id)
