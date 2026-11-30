from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

_MONTHS = {
    "januari": 1,
    "jan": 1,
    "februari": 2,
    "feb": 2,
    "maret": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "mei": 5,
    "juni": 6,
    "jun": 6,
    "juli": 7,
    "jul": 7,
    "agustus": 8,
    "agu": 8,
    "agst": 8,
    "september": 9,
    "sep": 9,
    "oktober": 10,
    "okt": 10,
    "november": 11,
    "nov": 11,
    "desember": 12,
    "des": 12,
}

_MONTH_PATTERN = "|".join(sorted(_MONTHS, key=len, reverse=True))
_TEXT_DATE = re.compile(
    rf"(?:\b(?:tanggal|tgl)\s*)?(\d{{1,2}})\s*({_MONTH_PATTERN})\s*(\d{{4}})?",
    re.IGNORECASE,
)
_NUMERIC_DATE = re.compile(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b")
_RELATIVE_DATE = re.compile(r"\b(kemarin|besok|hari ini)\b", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ParsedDate:
    value: date
    matched_text: str


def _safe_date(day: int, month: int, year: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def parse_date(raw_text: str, *, reference: date | None = None) -> ParsedDate | None:
    today = reference or date.today()

    match = _TEXT_DATE.search(raw_text)
    if match is not None:
        day = int(match.group(1))
        month = _MONTHS[match.group(2).lower()]
        year = int(match.group(3)) if match.group(3) else today.year
        parsed = _safe_date(day, month, year)
        if parsed is not None:
            return ParsedDate(value=parsed, matched_text=match.group(0))

    match = _NUMERIC_DATE.search(raw_text)
    if match is not None:
        day, month = int(match.group(1)), int(match.group(2))
        raw_year = match.group(3)
        year = today.year
        if raw_year is not None:
            year = int(raw_year)
            if year < 100:
                year += 2000 if year < 70 else 1900
        parsed = _safe_date(day, month, year)
        if parsed is not None:
            return ParsedDate(value=parsed, matched_text=match.group(0))

    match = _RELATIVE_DATE.search(raw_text)
    if match is not None:
        keyword = match.group(1).lower()
        offset = {"kemarin": -1, "besok": 1, "hari ini": 0}[keyword]
        return ParsedDate(value=today + timedelta(days=offset), matched_text=match.group(0))

    return None
