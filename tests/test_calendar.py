from datetime import date

import pytest

from india_fy import build_calendar, calendar_between, load_holidays, load_rules, shift_date, to_ics, upcoming, write_ics
from india_fy.cli import main

FY = "2025-26"


def dates(rule_id, **kw):
    return {e.period: e for e in build_calendar(FY, ids=[rule_id], **kw)}


def test_rules_have_sources_and_verification_dates():
    rules = load_rules()
    assert rules["due_dates"]
    for r in rules["due_dates"]:
        assert r.get("source"), r["id"]
        assert r.get("last_verified"), r["id"]


def test_monthly_gstr3b_unshifted():
    d = dates("gstr3b_monthly", shift="none")
    assert len(d) == 12
    assert d["Apr 2025"].due_date == date(2025, 5, 20)
    assert d["Mar 2026"].due_date == date(2026, 4, 20)


def test_weekend_shift():
    d = dates("gstr1_monthly")
    # 11-May-2025 is a Sunday -> Monday 12-May-2025
    ev = d["Apr 2025"]
    assert ev.original_due_date == date(2025, 5, 11) and ev.due_date == date(2025, 5, 12) and ev.shifted


def test_holiday_shift_and_previous_mode():
    # 15-Aug-2025 (Independence Day, Friday): PF for July -> Monday 18-Aug
    pf = dates("pf_ecr")["Jul 2025"]
    assert pf.original_due_date == date(2025, 8, 15) and pf.due_date == date(2025, 8, 18)
    prev = dates("pf_ecr", shift="previous_working_day")["Jul 2025"]
    assert prev.due_date == date(2025, 8, 14)


def test_custom_holidays(tmp_path):
    f = tmp_path / "h.yaml"
    f.write_text("holidays:\n  - {date: 2025-05-20, name: Local holiday}\n", encoding="utf-8")
    hol = load_holidays(f, years=[2025])
    ev = dates("gstr3b_monthly", holidays=hol)["Apr 2025"]
    assert ev.due_date == date(2025, 5, 21)


def test_tds_payment_march_exception():
    d = dates("tds_payment", shift="none")
    assert d["Feb 2026"].due_date == date(2026, 3, 7)
    assert d["Mar 2026"].due_date == date(2026, 4, 30)


def test_tds_returns_quarterly_with_q4_exception():
    d = {k.split()[0]: v.original_due_date for k, v in dates("tds_return_24q_26q").items()}
    assert d == {"Q1": date(2025, 7, 31), "Q2": date(2025, 10, 31), "Q3": date(2026, 1, 31), "Q4": date(2026, 5, 31)}
    f16a = {k.split()[0]: v.original_due_date for k, v in dates("form16a").items()}
    assert f16a["Q1"] == date(2025, 8, 15) and f16a["Q4"] == date(2026, 6, 15)


def test_qrmp_month_rules_skip_quarter_end():
    d = dates("pmt06", shift="none")
    assert len(d) == 8 and "Jun 2025" not in d
    assert d["Apr 2025"].due_date == date(2025, 5, 25)


def test_state_groups_for_qrmp_3b():
    mh = build_calendar(FY, ids=["gstr3b_qrmp_a", "gstr3b_qrmp_b"], state_code="27", shift="none")
    assert {e.id for e in mh} == {"gstr3b_qrmp_a"} and mh[0].due_date == date(2025, 7, 22)
    up = build_calendar(FY, ids=["gstr3b_qrmp_a", "gstr3b_qrmp_b"], state_code="9", shift="none")
    assert {e.id for e in up} == {"gstr3b_qrmp_b"} and up[0].due_date == date(2025, 7, 24)
    assert len(build_calendar(FY, ids=["gstr3b_qrmp_a", "gstr3b_qrmp_b"])) == 8


def test_annual_and_fixed():
    assert dates("gstr9", shift="none")[f"FY {FY}"].due_date == date(2026, 12, 31)
    assert dates("itr_non_audit", shift="none")[f"FY {FY}"].due_date == date(2026, 7, 31)
    adv = build_calendar(FY, ids=["advance_tax"], shift="none")
    assert [e.due_date for e in adv] == [date(2025, 6, 15), date(2025, 9, 15), date(2025, 12, 15), date(2026, 3, 15)]
    assert "15%" in adv[0].notes


def test_categories_filter_and_sorting():
    cal = build_calendar(FY, categories=["pf", "ESI"])
    assert {e.category for e in cal} == {"PF", "ESI"} and len(cal) == 24
    assert cal == sorted(cal, key=lambda e: (e.due_date, e.category, e.id))


def test_calendar_between_and_upcoming():
    may = calendar_between(date(2025, 5, 1), date(2025, 5, 31), categories=["TDS"], shift="none")
    names = {(e.id, e.period) for e in may}
    assert ("tds_return_24q_26q", "Q4 FY 2024-25") in names  # due 31-May-2025 from previous FY
    assert ("tds_payment", "Apr 2025") in names
    nxt = upcoming(10, today=date(2025, 7, 25), categories=["TDS"], shift="none")
    assert any(e.id == "tds_return_24q_26q" and e.due_date == date(2025, 7, 31) for e in nxt)


def test_shift_date_errors():
    with pytest.raises(ValueError):
        shift_date(date(2025, 1, 1), set(), mode="sideways")
    with pytest.raises(ValueError):
        shift_date(date(2025, 1, 1), set(), weekend_days=range(7))


def test_custom_rules_file(tmp_path):
    f = tmp_path / "r.yaml"
    f.write_text(
        "due_dates:\n"
        "  - {id: pt, name: Professional tax, category: PT, frequency: monthly, due: {day: last, month_offset: 0},"
        " source: state act, last_verified: 2026-11-27, shift: none}\n", encoding="utf-8")
    cal = build_calendar(FY, rules_path=f)
    assert cal[0].due_date == date(2025, 4, 30) and cal[10].due_date == date(2026, 2, 28)
    bad = tmp_path / "bad.yaml"
    bad.write_text("foo: 1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_rules(bad)
    bad.write_text("due_dates:\n  - {id: x, name: x, category: X, frequency: weekly, due: {day: 1}}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        build_calendar(FY, rules_path=bad)


def test_ics_export(tmp_path):
    cal = build_calendar(FY, categories=["GST"], state_code="27")
    text = to_ics(cal, calendar_name="Rao, & Co; GST")
    assert text.startswith("BEGIN:VCALENDAR\r\n") and text.endswith("END:VCALENDAR\r\n")
    assert text.count("BEGIN:VEVENT") == len(cal)
    assert "X-WR-CALNAME:Rao\\, & Co\\; GST" in text
    assert "DTSTART;VALUE=DATE:20250512" in text  # GSTR-1 April, shifted
    assert all(len(line.encode()) <= 75 for line in text.split("\r\n"))
    assert "TRIGGER:-P2D" in text
    uids = [l for l in text.split("\r\n") if l.startswith("UID:")]
    assert len(uids) == len(set(uids))
    p = write_ics(tmp_path / "c.ics", cal, alarm_days_before=None)
    assert "VALARM" not in p.read_text(encoding="utf-8")


def test_cli(tmp_path, capsys):
    assert main(["info", "2025-06-15"]) == 0
    out = capsys.readouterr().out
    assert "FY 2025-26" in out and "AY 2026-27" in out and "062025" in out
    ics = tmp_path / "x.ics"
    assert main(["calendar", "--fy", FY, "--category", "TDS", "--ics", str(ics)]) == 0
    assert ics.exists() and "TDS" in capsys.readouterr().out
    assert main(["calendar", "--fy", FY, "--no-shift", "--state", "27", "--category", "GST"]) == 0
    assert main(["calendar", "--fy", "bad"]) == 2
    assert main(["upcoming", "--days", "5"]) == 0
