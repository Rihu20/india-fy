"""Financial year, assessment year, quarters, GST return periods and QRMP mapping.

Indian financial year (FY) runs 1 April - 31 March. The assessment year (AY)
is the year after the FY (income of FY 2025-26 is assessed in AY 2026-27).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from importlib import resources
from typing import Any, Dict, List, Tuple, Union

DateLike = Union[date, datetime, str]

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def to_date(value: DateLike) -> date:
    """Accept ``date``, ``datetime`` or ISO / dd-mm-yyyy / dd/mm/yyyy strings."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot read date {value!r} (use YYYY-MM-DD or DD-MM-YYYY)")


def month_end(year: int, month: int) -> date:
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    return nxt - timedelta(days=1)


def add_months(year: int, month: int, n: int) -> Tuple[int, int]:
    """(year, month) shifted by ``n`` months."""
    idx = year * 12 + (month - 1) + n
    return idx // 12, idx % 12 + 1


@dataclass(frozen=True)
class FinancialYear:
    """A financial year identified by its starting calendar year (2025 -> FY 2025-26)."""

    start_year: int

    @classmethod
    def from_date(cls, value: DateLike) -> "FinancialYear":
        d = to_date(value)
        return cls(d.year if d.month >= 4 else d.year - 1)

    @classmethod
    def parse(cls, text: Union[str, int, "FinancialYear"]) -> "FinancialYear":
        """Parse ``"2025-26"``, ``"FY 2025-26"``, ``"2025-2026"``, ``"FY26"``, ``"2526"`` or ``2025``."""
        if isinstance(text, FinancialYear):
            return text
        if isinstance(text, int):
            return cls(text)
        s = str(text).upper().replace("FY", "").replace("AY", "").strip()
        m = re.fullmatch(r"(\d{4})\s*[-/]\s*(\d{2}|\d{4})", s)
        if m:
            start, end = int(m.group(1)), int(m.group(2)[-2:])
            if (start + 1) % 100 != end:
                raise ValueError(f"{text!r}: years must be consecutive, e.g. 2025-26")
            return cls(start)
        if re.fullmatch(r"\d{4}", s):
            if 1990 <= int(s) <= 2199:
                return cls(int(s))  # "2025" = FY starting April 2025
            a, b = int(s[:2]), int(s[2:])
            if (a + 1) % 100 == b:  # compact "2526"
                return cls(2000 + a)
            raise ValueError(f"Cannot read financial year {text!r}")
        if re.fullmatch(r"\d{2}", s):  # "FY26" = year ending March 2026
            return cls(2000 + int(s) - 1)
        raise ValueError(f"Cannot read financial year {text!r}")

    @property
    def start(self) -> date:
        return date(self.start_year, 4, 1)

    @property
    def end(self) -> date:
        return date(self.start_year + 1, 3, 31)

    @property
    def label(self) -> str:
        """``"2025-26"``"""
        return f"{self.start_year}-{(self.start_year + 1) % 100:02d}"

    def __str__(self) -> str:
        return f"FY {self.label}"

    @property
    def assessment_year(self) -> str:
        """``"2026-27"`` for FY 2025-26 (1961 Act concept; kept for compatibility)."""
        return FinancialYear(self.start_year + 1).label

    @property
    def tax_year(self) -> str:
        """Income-tax Act, 2025 "tax year": the FY itself (``"2026-27"`` for FY 2026-27)."""
        return self.label

    @property
    def income_tax_year_label(self) -> str:
        """``"Tax year 2026-27"`` from FY 2026-27, ``"AY 2025-26"`` for earlier FYs."""
        return income_tax_year_label(self.start)

    def contains(self, value: DateLike) -> bool:
        return self.start <= to_date(value) <= self.end

    def months(self) -> List[Tuple[int, int]]:
        """(year, month) for Apr .. Mar."""
        return [add_months(self.start_year, 4, i) for i in range(12)]

    def quarter_range(self, quarter: int) -> Tuple[date, date]:
        """Start and end dates of Q1 (Apr-Jun) .. Q4 (Jan-Mar)."""
        if quarter not in (1, 2, 3, 4):
            raise ValueError("quarter must be 1-4")
        sy, sm = add_months(self.start_year, 4, (quarter - 1) * 3)
        ey, em = add_months(sy, sm, 2)
        return date(sy, sm, 1), month_end(ey, em)

    def next(self) -> "FinancialYear":
        return FinancialYear(self.start_year + 1)

    def previous(self) -> "FinancialYear":
        return FinancialYear(self.start_year - 1)


@lru_cache(maxsize=None)
def tax_law() -> Dict[str, Any]:
    """Contents of ``data/tax_law.yaml`` (cut-over date of the Income-tax Act, 2025)."""
    import yaml

    text = resources.files("india_fy").joinpath("data").joinpath("tax_law.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)


def act_2025_from() -> date:
    """Date from which the Income-tax Act, 2025 applies (01-Apr-2026)."""
    return to_date(tax_law()["income_tax_act_2025_from"])


def uses_tax_year(value: DateLike) -> bool:
    """``True`` if the date falls under the Income-tax Act, 2025 ("tax year" instead of AY)."""
    return FinancialYear.from_date(value).start >= act_2025_from()


def tax_year_from_date(value: DateLike) -> str:
    """Tax year under the Income-tax Act, 2025: the financial year itself.

    ``tax_year_from_date("2026-06-15") -> "2026-27"``. For dates before 01-Apr-2026
    this still returns the FY label, but the 1961 Act used the assessment year; see
    :func:`income_tax_year_label`.
    """
    return FinancialYear.from_date(value).label


def income_tax_year_label(value: DateLike) -> str:
    """The right income-tax year label for a date.

    * From 01-Apr-2026 (Income-tax Act, 2025): ``"Tax year 2026-27"`` (same as the FY).
    * Before that (Income-tax Act, 1961): ``"AY 2025-26"`` (the year after the FY).
    """
    fy = FinancialYear.from_date(value)
    if uses_tax_year(value):
        return f"Tax year {fy.label}"
    return f"AY {fy.assessment_year}"


def fy_from_date(value: DateLike) -> str:
    """``fy_from_date("2025-06-15") -> "2025-26"``"""
    return FinancialYear.from_date(value).label


def ay_from_date(value: DateLike) -> str:
    """``ay_from_date("2025-06-15") -> "2026-27"``

    Kept for backward compatibility: it always returns the year after the FY. From
    01-Apr-2026 the Income-tax Act, 2025 uses a "tax year" (= the FY) instead; use
    :func:`income_tax_year_label` or :func:`tax_year_from_date` for those dates.
    """
    return FinancialYear.from_date(value).assessment_year


def fy_quarter(value: DateLike) -> int:
    """FY quarter 1-4 (Q1 = Apr-Jun). Same quarters are used for TDS returns and QRMP."""
    d = to_date(value)
    return ((d.month - 4) % 12) // 3 + 1


def tds_quarter(value: DateLike) -> str:
    """``"Q1"`` .. ``"Q4"`` - TDS/TCS return quarter of a deduction date."""
    return f"Q{fy_quarter(value)}"


def gst_period(value: DateLike) -> str:
    """GST return period code ``MMYYYY`` (``"042025"`` for April 2025)."""
    d = to_date(value)
    return f"{d.month:02d}{d.year}"


def parse_gst_period(code: str) -> Tuple[date, date]:
    """``"042025"`` -> (2025-04-01, 2025-04-30). Raises ValueError if malformed."""
    if not re.fullmatch(r"(0[1-9]|1[0-2])\d{4}", str(code)):
        raise ValueError(f"GST period {code!r} must be MMYYYY")
    m, y = int(code[:2]), int(code[2:])
    return date(y, m, 1), month_end(y, m)


def gst_fy_label(value: DateLike) -> str:
    """FY as used on the GST portal: ``"2025-26"``."""
    return fy_from_date(value)


@dataclass(frozen=True)
class QRMPInfo:
    """Where a month sits in the GST QRMP scheme."""

    quarter: int
    month_in_quarter: int
    quarter_return_period: str  # MMYYYY of the quarter's last month (used for GSTR-1/3B)
    is_quarter_end_month: bool
    files_iff: bool  # IFF optional in months 1 and 2
    pays_pmt06: bool  # PMT-06 in months 1 and 2
    quarter_months: Tuple[str, str, str]


def qrmp_info(value: DateLike) -> QRMPInfo:
    """QRMP mapping for the month containing ``value``."""
    d = to_date(value)
    q = fy_quarter(d)
    fy = FinancialYear.from_date(d)
    start, end = fy.quarter_range(q)
    miq = (d.month - start.month) % 12 + 1
    months = tuple(gst_period(date(*add_months(start.year, start.month, i), 1)) for i in range(3))
    return QRMPInfo(q, miq, gst_period(end), miq == 3, miq < 3, miq < 3, months)  # type: ignore[arg-type]


def period_label(year: int, month: int) -> str:
    return f"{MONTHS[month - 1]} {year}"
