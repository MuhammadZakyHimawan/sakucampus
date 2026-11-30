from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from app.core.categories import ExpenseCategory, IncomeCategory, TransactionType
from app.modules.nlp.amount_parser import parse_amount_and_description
from app.modules.nlp.classifier import BACKEND_ROOT, classify_text
from app.modules.nlp.date_parser import parse_date

CONFIDENCE_CONFIRMATION_THRESHOLD = 0.55
DEFAULT_METRICS_PATH = BACKEND_ROOT / "ml" / "artifacts" / "metrics.json"


@dataclass(frozen=True, slots=True)
class ParsedTransactionResult:
    raw_text: str
    amount: int | None
    type: TransactionType
    category: ExpenseCategory | IncomeCategory
    description: str
    confidence: float
    needs_confirmation: bool
    model_name: str
    date: date | None = None


def _has_amount(text: str) -> bool:
    return parse_amount_and_description(text).amount is not None


def _merge_connected(
    parts: list[str],
    connector: str,
) -> list[str]:
    if len(parts) < 2:
        return parts
    merged: list[str] = []
    current = parts[0]
    for part in parts[1:]:
        if _has_amount(current) and _has_amount(part):
            merged.append(current)
            current = part
        else:
            current = f"{current} {connector} {part}"
    merged.append(current)
    return merged


def _split_clauses(raw_text: str) -> list[str]:
    clauses = [
        part.strip() for part in re.split(r"\s*;\s*|\s*,\s+", raw_text.strip()) if part.strip()
    ]
    expanded: list[str] = []
    for clause in clauses:
        connected = re.split(r"\s+\b(?:dan|lalu|terus|serta)\b\s+", clause, flags=re.IGNORECASE)
        expanded.extend(_merge_connected([part.strip() for part in connected], "dan"))

    final: list[str] = []
    for clause in expanded:
        repeated = re.split(
            r"\s+(?=(?:beli|membeli|bayar|membayar)\b)",
            clause,
            flags=re.IGNORECASE,
        )
        final.extend(_merge_connected([part.strip() for part in repeated], ""))
    return [part for part in final if part]


def _strip_date(text: str, matched: str) -> str:
    cleaned = re.sub(re.escape(matched), " ", text, count=1, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" \t\r\n-:;,./")
    return cleaned


def parse_transactions_text(
    raw_text: str,
    *,
    model_path: str | None = None,
    reference_date: date | None = None,
) -> list[ParsedTransactionResult]:
    clauses = _split_clauses(raw_text)
    results: list[ParsedTransactionResult] = []
    inherited_date: date | None = None

    for clause in clauses:
        date_info = parse_date(clause, reference=reference_date)
        if date_info is not None:
            inherited_date = date_info.value
        item_date = date_info.value if date_info is not None else inherited_date
        working = _strip_date(clause, date_info.matched_text) if date_info else clause
        amount_info = parse_amount_and_description(working)
        if len(clauses) > 1 and amount_info.amount is None:
            continue
        cls_info = classify_text(working, model_path=model_path)
        needs_confirmation = (
            amount_info.amount is None or cls_info.confidence < CONFIDENCE_CONFIRMATION_THRESHOLD
        )
        results.append(
            ParsedTransactionResult(
                raw_text=clause,
                amount=amount_info.amount,
                type=cls_info.tx_type,
                category=cls_info.category,
                description=amount_info.clean_description,
                confidence=cls_info.confidence,
                needs_confirmation=needs_confirmation,
                model_name=cls_info.model_name,
                date=item_date,
            )
        )

    return results


def parse_transaction_text(
    raw_text: str,
    *,
    model_path: str | None = None,
    reference_date: date | None = None,
) -> ParsedTransactionResult:
    results = parse_transactions_text(
        raw_text,
        model_path=model_path,
        reference_date=reference_date,
    )
    if results:
        return results[0]
    return ParsedTransactionResult(
        raw_text=raw_text.strip(),
        amount=None,
        type="expense",
        category="Lainnya",
        description=raw_text.strip() or "Transaksi",
        confidence=0.0,
        needs_confirmation=True,
        model_name="EmptyInputFallback",
    )


def load_nlp_metrics(metrics_path: Path | None = None) -> dict[str, Any] | None:
    target = metrics_path or DEFAULT_METRICS_PATH
    if not target.exists():
        return None
    return json.loads(target.read_text(encoding="utf-8"))
