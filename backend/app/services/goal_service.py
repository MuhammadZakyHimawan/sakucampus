from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import case, desc, func, select
from sqlalchemy.orm import Session

from app.core.categories import TransactionSource
from app.models import Goal, GoalContribution, GoalWithdrawal, Transaction
from app.schemas.goal import GoalContributionCreate, GoalCreate, GoalOut, GoalUpdate
from app.services.errors import ResourceNotFoundError, ValidationDomainError


def _contributed_amount_expr():
    return func.coalesce(
        select(func.sum(GoalContribution.amount))
        .where(GoalContribution.goal_id == Goal.id)
        .scalar_subquery(),
        0,
    )


def _withdrawn_amount_expr():
    return func.coalesce(
        select(func.sum(GoalWithdrawal.amount))
        .where(GoalWithdrawal.goal_id == Goal.id)
        .scalar_subquery(),
        0,
    )


def _saved_amount_expr():
    contributed = _contributed_amount_expr()
    withdrawn = _withdrawn_amount_expr()
    return case(
        (withdrawn >= Goal.target_amount, Goal.target_amount),
        else_=contributed - withdrawn,
    )


def _goal_amounts(db: Session, goal_id: uuid.UUID) -> tuple[int, int]:
    contributed = db.scalar(
        select(func.coalesce(func.sum(GoalContribution.amount), 0)).where(
            GoalContribution.goal_id == goal_id
        )
    )
    withdrawn = db.scalar(
        select(func.coalesce(func.sum(GoalWithdrawal.amount), 0)).where(
            GoalWithdrawal.goal_id == goal_id
        )
    )
    return int(contributed or 0), int(withdrawn or 0)


def _saved_amount(db: Session, goal: Goal) -> int:
    contributed, withdrawn = _goal_amounts(db, goal.id)
    if withdrawn >= goal.target_amount:
        return goal.target_amount
    return max(0, contributed - withdrawn)


def _is_disbursed(goal: Goal, withdrawn: int) -> bool:
    return withdrawn >= goal.target_amount


def _get_goal_model(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
) -> Goal:
    goal = db.scalar(
        select(Goal).where(
            Goal.id == goal_id,
            Goal.user_id == user_id,
        )
    )
    if goal is None:
        raise ResourceNotFoundError("Target tabungan tidak ditemukan")
    return goal


def find_goal_by_name(db: Session, user_id: uuid.UUID, name: str) -> Goal | None:
    normalized = name.strip().lower()
    return db.scalar(
        select(Goal).where(
            Goal.user_id == user_id,
            func.lower(Goal.name) == normalized,
        )
    )


def list_goals(db: Session, user_id: uuid.UUID) -> list[GoalOut]:
    saved_expr = _saved_amount_expr().label("saved_amount")
    withdrawn_expr = _withdrawn_amount_expr().label("withdrawn_amount")
    stmt = (
        select(Goal, saved_expr, withdrawn_expr)
        .where(Goal.user_id == user_id)
        .order_by(Goal.deadline.asc(), Goal.created_at.asc())
    )
    rows = db.execute(stmt).all()
    return [
        GoalOut(
            id=goal.id,
            name=goal.name,
            target_amount=goal.target_amount,
            saved_amount=int(saved_amount),
            withdrawn_amount=int(withdrawn_amount),
            is_disbursed=_is_disbursed(goal, int(withdrawn_amount)),
            deadline=goal.deadline,
        )
        for goal, saved_amount, withdrawn_amount in rows
    ]


def get_goal(db: Session, user_id: uuid.UUID, goal_id: uuid.UUID) -> GoalOut:
    saved_expr = _saved_amount_expr().label("saved_amount")
    withdrawn_expr = _withdrawn_amount_expr().label("withdrawn_amount")
    stmt = select(Goal, saved_expr, withdrawn_expr).where(
        Goal.id == goal_id, Goal.user_id == user_id
    )
    row = db.execute(stmt).first()
    if row is None:
        raise ResourceNotFoundError("Target tabungan tidak ditemukan")
    goal, saved_amount, withdrawn_amount = row
    return GoalOut(
        id=goal.id,
        name=goal.name,
        target_amount=goal.target_amount,
        saved_amount=int(saved_amount),
        withdrawn_amount=int(withdrawn_amount),
        is_disbursed=_is_disbursed(goal, int(withdrawn_amount)),
        deadline=goal.deadline,
    )


def create_goal_with_evaluation(
    db: Session,
    user_id: uuid.UUID,
    payload: GoalCreate,
) -> tuple[GoalOut, object]:
    goal = Goal(
        user_id=user_id,
        name=payload.name,
        target_amount=payload.target_amount,
        deadline=payload.deadline,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)

    from app.modules.rule_engine.service import evaluate_user_finances

    evaluation = evaluate_user_finances(db, user_id, persist_notifications=True)
    return (
        GoalOut(
            id=goal.id,
            name=goal.name,
            target_amount=goal.target_amount,
            saved_amount=0,
            deadline=goal.deadline,
        ),
        evaluation,
    )


def create_goal(db: Session, user_id: uuid.UUID, payload: GoalCreate) -> GoalOut:
    goal_out, _ = create_goal_with_evaluation(db, user_id, payload)
    return goal_out


def update_goal_with_evaluation(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    payload: GoalUpdate,
) -> tuple[GoalOut, object]:
    goal = _get_goal_model(db, user_id, goal_id)
    updates = payload.model_dump(exclude_unset=True)

    next_target = updates.get("target_amount")
    if next_target is not None and next_target != goal.target_amount:
        _, withdrawn = _goal_amounts(db, goal.id)
        if withdrawn > 0:
            raise ValidationDomainError(
                "Nominal target tidak dapat diubah setelah tabungan dicairkan."
            )

    for field, value in updates.items():
        setattr(goal, field, value)
    db.commit()

    from app.modules.rule_engine.service import evaluate_user_finances

    evaluation = evaluate_user_finances(db, user_id, persist_notifications=True)
    return get_goal(db, user_id, goal_id), evaluation


def update_goal(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    payload: GoalUpdate,
) -> GoalOut:
    goal_out, _ = update_goal_with_evaluation(db, user_id, goal_id, payload)
    return goal_out


def delete_goal(db: Session, user_id: uuid.UUID, goal_id: uuid.UUID) -> None:
    goal = _get_goal_model(db, user_id, goal_id)
    db.delete(goal)
    db.commit()


def add_contribution_with_evaluation(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    payload: GoalContributionCreate,
    *,
    source: TransactionSource = "manual",
) -> tuple[GoalOut, object]:
    goal = _get_goal_model(db, user_id, goal_id)
    saved_before = _saved_amount(db, goal)

    if saved_before >= goal.target_amount:
        raise ValidationDomainError(
            f"Target tabungan '{goal.name}' sudah tercapai. Setoran tambahan tidak dapat dilakukan."
        )
    if saved_before + payload.amount > goal.target_amount:
        remaining = goal.target_amount - saved_before
        raise ValidationDomainError(
            f"Setoran melebihi sisa target '{goal.name}'. Sisa target saat ini hanya {remaining}."
        )

    transaction = Transaction(
        user_id=user_id,
        description=f"Menabung: {goal.name}",
        amount=payload.amount,
        type="savings",
        category="Tabungan",
        date=date.today(),
        source=source,
        note=payload.note if payload.note else None,
    )
    db.add(transaction)
    db.flush()

    contribution = GoalContribution(
        goal_id=goal.id,
        amount=payload.amount,
        note=payload.note if payload.note else None,
        transaction_id=transaction.id,
    )
    db.add(contribution)
    db.commit()

    from app.modules.rule_engine.service import evaluate_user_finances

    evaluation = evaluate_user_finances(db, user_id, persist_notifications=True)
    return get_goal(db, user_id, goal.id), evaluation


def disburse_goal_with_evaluation(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    *,
    source: TransactionSource = "manual",
    note: str | None = None,
) -> tuple[GoalOut, object]:
    goal = _get_goal_model(db, user_id, goal_id)
    contributed, withdrawn = _goal_amounts(db, goal.id)

    if _is_disbursed(goal, withdrawn):
        raise ValidationDomainError(f"Tabungan '{goal.name}' sudah dicairkan.")

    available = contributed - withdrawn
    if available < goal.target_amount:
        raise ValidationDomainError(
            f"Tabungan '{goal.name}' baru terkumpul {available} dari "
            f"{goal.target_amount}. Pencairan hanya dapat dilakukan saat progres 100%."
        )

    transaction = Transaction(
        user_id=user_id,
        description=f"Cairkan tabungan: {goal.name}",
        amount=goal.target_amount,
        type="savings_withdrawal",
        category="Tabungan",
        date=date.today(),
        source=source,
        note=note if note else None,
    )
    db.add(transaction)
    db.flush()

    withdrawal = GoalWithdrawal(
        goal_id=goal.id,
        amount=goal.target_amount,
        note=note if note else None,
        transaction_id=transaction.id,
    )
    db.add(withdrawal)
    db.commit()

    from app.modules.rule_engine.service import evaluate_user_finances

    evaluation = evaluate_user_finances(db, user_id, persist_notifications=True)
    return get_goal(db, user_id, goal.id), evaluation


def disburse_goal(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    *,
    source: TransactionSource = "manual",
    note: str | None = None,
) -> GoalOut:
    goal_out, _ = disburse_goal_with_evaluation(
        db,
        user_id,
        goal_id,
        source=source,
        note=note,
    )
    return goal_out


def add_withdrawal_with_evaluation(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    payload: GoalContributionCreate,
    *,
    source: TransactionSource = "manual",
) -> tuple[GoalOut, object]:
    goal = _get_goal_model(db, user_id, goal_id)

    if payload.amount != goal.target_amount:
        raise ValidationDomainError(
            "Penarikan sebagian tidak didukung. Gunakan pencairan penuh saat "
            "progres tabungan sudah 100%."
        )

    return disburse_goal_with_evaluation(
        db,
        user_id,
        goal_id,
        source=source,
        note=payload.note,
    )


def add_withdrawal(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    payload: GoalContributionCreate,
    *,
    source: TransactionSource = "manual",
) -> GoalOut:
    goal_out, _ = add_withdrawal_with_evaluation(db, user_id, goal_id, payload, source=source)
    return goal_out


def add_contribution(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    payload: GoalContributionCreate,
    *,
    source: TransactionSource = "manual",
) -> GoalOut:
    goal_out, _ = add_contribution_with_evaluation(db, user_id, goal_id, payload, source=source)
    return goal_out


def list_contributions(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
) -> list[GoalContribution]:
    goal = _get_goal_model(db, user_id, goal_id)
    stmt = (
        select(GoalContribution)
        .where(GoalContribution.goal_id == goal.id)
        .order_by(desc(GoalContribution.contributed_at))
    )
    return list(db.scalars(stmt).all())
