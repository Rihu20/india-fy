"""Compliance due-date calendar from a YAML rule file, with weekend/holiday shifting."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from importlib import resources
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Union

import yaml

from .periods import FinancialYear, add_months, month_end, period_label

PathLike = Union[str, Path]


@dataclass
class DueDate:
    """One compliance deadline."""

    id: str
    name: str
    category: str
    period: str  # "Apr 2025", "Q1 FY 2025-26", "FY 2024-25", ...
    due_date: date  # after shifting
    original_due_date: date
    source: str = ""
    notes: str = ""

    @property
    def shifted(self) -> bool:
        return self.due_date != self.original_due_date


# ----------------------------------------------------------------- loading
def _read_yaml(path: Optional[PathLike], default: str) -> Dict[str, Any]:
    if path:
        text = Path(path).read_text(encoding="utf-8")
    else:
        text = resources.files("india_fy").joinpath("data").joinpath(default).read_text(encoding="utf-8")
    return yaml.safe_load(text) or {}


def load_rules(path: Optional[PathLike] = None) -> Dict[str, Any]:
    """Load the due-date rule file (bundled ``due_dates.yaml`` by default)."""
    data = _read_yaml(path, "due_dates.yaml")
    if "due_dates" not in data:
        raise ValueError("Rule file must have a 'due_dates' list")
    return data


def load_holidays(path: Optional[PathLike] = None, years: Iterable[int] = ()) -> Set[date]:
    """Holiday dates from a YAML file (``holidays`` list and ``recurring`` month/day)."""
    data = _read_yaml(path, "holidays.yaml")
    out: Set[date] = set()
    for h in data.get("holidays") or []:
        d = h["date"] if isinstance(h["date"], date) else date.fromisoformat(str(h["date"]))
        out.add(d)
    for r in data.get("recurring") or []:
        for y in years:
            out.add(date(y, int(r["month"]), int(r["day"])))
    return out


# ------------------------------------------------------------------ shifting
def shift_date(d: date, holidays: Set[date], weekend_days: Sequence[int] = (5, 6),
               mode: str = "next_working_day") -> date:
    """Move ``d`` off weekends/holidays. ``mode``: next_working_day | previous_working_day | none."""
    if mode == "none":
        return d
    if mode not in ("next_working_day", "previous_working_day"):
        raise ValueError(f"Unknown shift mode {mode!r}")
    step = timedelta(days=1 if mode == "next_working_day" else -1)
    guard = 0
    while d.weekday() in weekend_days or d in holidays:
        d += step
        guard += 1
        if guard > 31:
            raise ValueError("Could not find a working day within 31 days - check weekend/holiday settings")
    return d


# ------------------------------------------------------------------- rules
def _make_date(year: int, month: int, day: Union[int, str]) -> date:
    last = month_end(year, month)
    if day == "last":
        return last
    return date(year, month, min(int(day), last.day))


def _after(year: int, month: int, rule: Dict[str, Any]) -> date:
    y, m = add_months(year, month, int(rule.get("month_offset", 0)))
    return _make_date(y, m, rule["day"])


def _expand(rule: Dict[str, Any], fy: FinancialYear) -> List[Dict[str, Any]]:
    """Raw (period label, date) items for one rule and FY, before shifting."""
    freq = rule["frequency"]
    exc = {int(k): v for k, v in (rule.get("exceptions") or {}).items()}
    items = []
    if freq in ("monthly", "qrmp_month"):
        for i, (y, m) in enumerate(fy.months()):
            if freq == "qrmp_month" and i % 3 == 2:
                continue  # quarter-end month: no IFF / PMT-06
            items.append({"period": period_label(y, m), "date": _after(y, m, exc.get(m, rule["due"]))})
    elif freq == "quarterly":
        for q in (1, 2, 3, 4):
            _, end = fy.quarter_range(q)
            items.append({"period": f"Q{q} {fy}", "date": _after(end.year, end.month, exc.get(q, rule["due"]))})
    elif freq == "annual":
        due = rule["due"]
        d = _make_date(fy.end.year, int(due["month"]), due["day"])
        if d <= fy.end:
            d = _make_date(fy.end.year + 1, int(due["month"]), due["day"])
        items.append({"period": str(fy), "date": d})
    elif freq == "fixed":
        for spec in rule["dates"]:
            year = fy.start_year if int(spec["month"]) >= 4 else fy.start_year + 1
            items.append({"period": str(fy), "date": _make_date(year, int(spec["month"]), spec["day"]),
                          "notes": spec.get("label", "")})
    else:
        raise ValueError(f"Rule {rule.get('id')}: unknown frequency {freq!r}")
    return items


def build_calendar(
    fy: Union[str, int, FinancialYear],
    categories: Optional[Sequence[str]] = None,
    state_code: Optional[str] = None,
    ids: Optional[Sequence[str]] = None,
    holidays: Optional[Set[date]] = None,
    shift: Optional[str] = None,
    rules_path: Optional[PathLike] = None,
) -> List[DueDate]:
    """All due dates for **periods** of a financial year (some fall in the next FY).

    Args:
        categories: e.g. ``["GST", "TDS"]`` (case-insensitive).
        state_code: GST state code; rules restricted to state groups are filtered.
        ids: only these rule ids.
        holidays: dates to skip (default: bundled national holidays).
        shift: override the shift mode for every rule.
    """
    year = FinancialYear.parse(fy)
    rules = load_rules(rules_path)
    settings = rules.get("settings", {})
    weekend = settings.get("weekend_days", [5, 6])
    if holidays is None:
        holidays = load_holidays(years=range(year.start_year, year.start_year + 3))
    groups = rules.get("state_groups", {})
    cats = {c.upper() for c in categories} if categories else None
    out: List[DueDate] = []
    for rule in rules["due_dates"]:
        if cats and rule["category"].upper() not in cats:
            continue
        if ids and rule["id"] not in ids:
            continue
        if state_code and rule.get("states"):
            members = groups.get(rule["states"], rule["states"])
            if str(state_code).zfill(2) not in members:
                continue
        mode = shift or rule.get("shift") or settings.get("default_shift", "none")
        for item in _expand(rule, year):
            orig = item["date"]
            out.append(DueDate(rule["id"], rule["name"], rule["category"], item["period"],
                               shift_date(orig, holidays, weekend, mode), orig, str(rule.get("source", "")),
                               item.get("notes", "")))
    out.sort(key=lambda d: (d.due_date, d.category, d.id))
    return out


def calendar_between(start: date, end: date, **kwargs: Any) -> List[DueDate]:
    """Due dates falling between ``start`` and ``end`` (inclusive), across FYs."""
    first = FinancialYear.from_date(start).previous()
    last = FinancialYear.from_date(end)
    out: List[DueDate] = []
    fy = first
    while fy.start_year <= last.start_year:
        out.extend(d for d in build_calendar(fy, **kwargs) if start <= d.due_date <= end)
        fy = fy.next()
    out.sort(key=lambda d: (d.due_date, d.category, d.id))
    return out


def upcoming(days: int = 30, today: Optional[date] = None, **kwargs: Any) -> List[DueDate]:
    """Due dates in the next ``days`` days."""
    today = today or date.today()
    return calendar_between(today, today + timedelta(days=days), **kwargs)
