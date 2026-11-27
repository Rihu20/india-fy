from datetime import date, datetime

import pytest

from india_fy import (
    FinancialYear,
    ay_from_date,
    fy_from_date,
    fy_quarter,
    gst_period,
    parse_gst_period,
    qrmp_info,
    tds_quarter,
)
from india_fy.periods import add_months, to_date


@pytest.mark.parametrize(
    "d,fy,ay",
    [
        ("2025-04-01", "2025-26", "2026-27"),
        ("2025-03-31", "2024-25", "2025-26"),
        ("2026-01-15", "2025-26", "2026-27"),
        ("1999-12-31", "1999-00", "2000-01"),
        (date(2099, 4, 1), "2099-00", "2100-01"),
    ],
)
def test_fy_ay(d, fy, ay):
    assert fy_from_date(d) == fy and ay_from_date(d) == ay


@pytest.mark.parametrize("text", ["2025-26", "FY 2025-26", "fy2025-26", "2025-2026", "2025/26", "FY26", "2526", "2025", 2025])
def test_parse_fy(text):
    assert FinancialYear.parse(text).start_year == 2025


@pytest.mark.parametrize("bad", ["2025-27", "abc", "1234", "20-21-22"])
def test_parse_fy_bad(bad):
    with pytest.raises(ValueError):
        FinancialYear.parse(bad)


def test_fy_object():
    fy = FinancialYear(2025)
    assert str(fy) == "FY 2025-26" and fy.start == date(2025, 4, 1) and fy.end == date(2026, 3, 31)
    assert fy.contains("2026-03-31") and not fy.contains("2026-04-01")
    assert fy.months()[0] == (2025, 4) and fy.months()[-1] == (2026, 3)
    assert fy.quarter_range(1) == (date(2025, 4, 1), date(2025, 6, 30))
    assert fy.quarter_range(4) == (date(2026, 1, 1), date(2026, 3, 31))
    assert fy.next().label == "2026-27" and fy.previous().label == "2024-25"
    with pytest.raises(ValueError):
        fy.quarter_range(5)


@pytest.mark.parametrize("month,q", [(4, 1), (6, 1), (7, 2), (9, 2), (10, 3), (12, 3), (1, 4), (3, 4)])
def test_quarters(month, q):
    d = date(2025 if month >= 4 else 2026, month, 10)
    assert fy_quarter(d) == q and tds_quarter(d) == f"Q{q}"


def test_gst_period():
    assert gst_period("2025-04-05") == "042025"
    assert gst_period(datetime(2026, 1, 31, 10)) == "012026"
    assert parse_gst_period("022024") == (date(2024, 2, 1), date(2024, 2, 29))
    for bad in ("132025", "42025", "abcdef"):
        with pytest.raises(ValueError):
            parse_gst_period(bad)


def test_qrmp():
    apr = qrmp_info("2025-04-15")
    assert (apr.quarter, apr.month_in_quarter, apr.quarter_return_period) == (1, 1, "062025")
    assert apr.files_iff and apr.pays_pmt06 and not apr.is_quarter_end_month
    assert apr.quarter_months == ("042025", "052025", "062025")
    jun = qrmp_info("2025-06-30")
    assert jun.is_quarter_end_month and not jun.files_iff
    feb = qrmp_info("2026-02-01")
    assert (feb.quarter, feb.month_in_quarter, feb.quarter_return_period) == (4, 2, "032026")


def test_helpers():
    assert add_months(2025, 11, 3) == (2026, 2)
    assert add_months(2025, 1, -1) == (2024, 12)
    assert to_date("15-06-2025") == date(2025, 6, 15) and to_date("15/06/2025") == date(2025, 6, 15)
    with pytest.raises(ValueError):
        to_date("June 15")
