"""Bank-statement CSV parsing with flexible column detection.

Real statements are messy: headers vary by bank and language, amounts may be
signed or split into debit/credit columns, and numbers may use Arabic-Indic
digits. This parser normalizes all of that into (date, description, amount)
rows where amount is signed SAR (positive = money in).
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from datetime import date, datetime

DATE_ALIASES = {"date", "transaction date", "posting date", "value date", "التاريخ", "تاريخ العملية", "تاريخ"}
DESCRIPTION_ALIASES = {
    "description", "details", "narration", "memo", "transaction details",
    "الوصف", "البيان", "التفاصيل", "وصف العملية",
}
AMOUNT_ALIASES = {"amount", "transaction amount", "المبلغ", "قيمة العملية"}
DEBIT_ALIASES = {"debit", "withdrawal", "withdrawals", "money out", "مدين", "سحب", "خصم"}
CREDIT_ALIASES = {"credit", "deposit", "deposits", "money in", "دائن", "إيداع", "ايداع"}

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y", "%Y/%m/%d", "%d %b %Y", "%d-%b-%Y")


@dataclass
class ParsedRow:
    date: date
    description: str
    amount: float


@dataclass
class ParseResult:
    rows: list[ParsedRow]
    skipped: int


def _normalize_header(header: str) -> str:
    return re.sub(r"\s+", " ", header.strip().lower().strip("﻿"))


def parse_amount(raw: str | None) -> float | None:
    """Parse a money string like '(1,250.50)', 'SAR 3,000', '٢٥٠٫٥٠' or '-75'."""
    if raw is None:
        return None
    text = str(raw).strip().translate(_ARABIC_DIGITS)
    if not text or text in {"-", "—"}:
        return None
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    text = re.sub(r"(?i)\b(sar|sr)\b|ر\.س|ريال", "", text)
    text = text.replace(",", "").replace("٫", ".").replace("٬", "").strip()
    if text.endswith("-"):
        negative = True
        text = text[:-1]
    try:
        value = float(text)
    except ValueError:
        return None
    return -abs(value) if negative else value


def parse_date(raw: str | None) -> date | None:
    if raw is None:
        return None
    text = str(raw).strip().translate(_ARABIC_DIGITS)
    if not text:
        return None
    # ISO timestamps: keep the date part.
    text = text.split("T")[0].split(" ")[0] if "T" in text else text
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _find_columns(headers: list[str]) -> dict[str, int]:
    normalized = [_normalize_header(h) for h in headers]
    columns: dict[str, int] = {}
    for role, aliases in (
        ("date", DATE_ALIASES),
        ("description", DESCRIPTION_ALIASES),
        ("amount", AMOUNT_ALIASES),
        ("debit", DEBIT_ALIASES),
        ("credit", CREDIT_ALIASES),
    ):
        for idx, header in enumerate(normalized):
            if header in aliases:
                columns[role] = idx
                break
    return columns


def parse_statement_csv(content: bytes | str) -> ParseResult:
    """Parse statement CSV bytes/str into normalized rows.

    Raises ValueError when the header row cannot be understood.
    """
    if isinstance(content, bytes):
        text = content.decode("utf-8-sig", errors="replace")
    else:
        text = content.lstrip("﻿")

    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel

    reader = csv.reader(io.StringIO(text), dialect)
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        raise ValueError("CSV file is empty")

    columns = _find_columns(rows[0])
    if "date" not in columns or "description" not in columns:
        raise ValueError(
            "Could not find date/description columns. Expected headers like "
            "'Date, Description, Amount' or 'التاريخ, الوصف, المبلغ'."
        )
    if "amount" not in columns and not ({"debit", "credit"} & columns.keys()):
        raise ValueError("Could not find an amount (or debit/credit) column.")

    parsed: list[ParsedRow] = []
    skipped = 0
    for row in rows[1:]:
        def cell(role: str) -> str | None:
            idx = columns.get(role)
            return row[idx] if idx is not None and idx < len(row) else None

        txn_date = parse_date(cell("date"))
        description = (cell("description") or "").strip()
        if "amount" in columns:
            amount = parse_amount(cell("amount"))
        else:
            debit = parse_amount(cell("debit")) or 0.0
            credit = parse_amount(cell("credit")) or 0.0
            amount = credit - abs(debit) if (debit or credit) else None

        if txn_date is None or not description or amount is None or amount == 0:
            skipped += 1
            continue
        parsed.append(ParsedRow(date=txn_date, description=description, amount=round(amount, 2)))

    parsed.sort(key=lambda r: r.date)
    return ParseResult(rows=parsed, skipped=skipped)
