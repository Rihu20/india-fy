from datetime import date
from pathlib import Path

import pytest
import yaml

from india_fy import (
    FinancialYear,
    ay_from_date,
    build_calendar,
    income_tax_year_label,
    load_holidays,
    tax_year_from_date,
    uses_tax_year,
)
from india_fy.cli import main
from india_fy.periods import act_2025_from

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "holidays_2026.yaml"


# ------------------------------------------------------------------ tax year
def test_cutover_date_from_config():
    assert act_2025_from() == date(2026, 4, 1)


@pytest.mark.parametrize(
    "d,label",
    [
        ("2026-04-01", "Tax year 2026-27"),
        ("2026-06-15", "Tax year 2026-27"),
        ("2027-03-31", "Tax year 2026-27"),
        ("2027-04-01", "Tax year 2027-28"),
        ("2026-03-31", "AY 2026-27"),
        ("2025-06-15", "AY 2026-27"),
        ("2019-12-01", "AY 2020-21"),
    ],
)
def test_income_tax_year_label(d, label):
    assert income_tax_year_label(d) == label


def test_uses_tax_year_and_tax_year_from_date():
    assert uses_tax_year("2026-04-01") and not uses_tax_year("2026-03-31")
    assert tax_year_from_date("2026-06-15") == "2026-27"


def test_ay_from_date_backward_compatible():
    assert ay_from_date("2025-06-15") == "2026-27"
    assert ay_from_date("2026-06-15") == "2027-28"  # still works, unchanged behaviour


def test_financial_year_properties():
    fy = FinancialYear(2026)
    assert fy.tax_year == "2026-27" and fy.income_tax_year_label == "Tax year 2026-27"
    assert FinancialYear(2025).income_tax_year_label == "AY 2026-27"


def test_cli_info_shows_tax_year(capsys):
    assert main(["info", "2026-06-15"]) == 0
    out = capsys.readouterr().out
    assert "Tax year 2026-27" in out and "Assessment year" not in out
    assert main(["info", "2026-03-15"]) == 0
    out = capsys.readouterr().out
    assert "AY 2026-27" in out and "Tax year" not in out


# ------------------------------------------------------------- holidays file
def test_example_file_entries_marked_verify():
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    names = {h["name"] for h in data["holidays"]}
    assert {"Holi", "Diwali (Deepavali)", "Christmas", "Good Friday"} <= names
    assert all(h.get("verify") is True for h in data["holidays"])
    assert all(h["date"].year == 2026 for h in data["holidays"])


def test_example_file_loads():
    hol = load_holidays(EXAMPLE, years=[2026])
    assert date(2026, 11, 8) in hol and date(2026, 12, 25) in hol and date(2026, 3, 4) in hol


def test_example_holidays_shift_due_dates():
    # GSTR-3B for Feb 2026 is due Friday 20-Mar-2026; add a holiday that day on top of the
    # example file and check the due date moves to Monday 23-Mar.
    hol = load_holidays(EXAMPLE, years=[2026]) | {date(2026, 3, 20)}
    ev = next(e for e in build_calendar("2025-26", ids=["gstr3b_monthly"], holidays=hol) if e.period == "Feb 2026")
    assert ev.original_due_date == date(2026, 3, 20) and ev.due_date == date(2026, 3, 23)


def test_cli_with_example_holidays(capsys):
    assert main(["calendar", "--fy", "2026-27", "--category", "GST", "--holidays", str(EXAMPLE)]) == 0
    out = capsys.readouterr().out
    assert "GSTR-3B" in out
