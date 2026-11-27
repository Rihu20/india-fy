"""``india-fy info <date>`` and ``india-fy calendar --fy 2025-26 [--ics file]``"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from typing import List, Optional

from . import __version__
from .calendar import build_calendar, load_holidays, upcoming
from .ics import write_ics
from .periods import FinancialYear, fy_quarter, gst_period, income_tax_year_label, qrmp_info, to_date, uses_tax_year


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="india-fy", description="Indian FY/AY, quarters, GST periods and due dates.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("info", help="FY, AY, quarter, GST period and QRMP info for a date")
    i.add_argument("date", nargs="?", help="YYYY-MM-DD (default today)")
    c = sub.add_parser("calendar", help="Compliance calendar for a financial year")
    c.add_argument("--fy", help="e.g. 2025-26 (default: current FY)")
    c.add_argument("--category", help="Comma list: GST,TDS,PF,ESI,ADVANCE_TAX,INCOME_TAX")
    c.add_argument("--state", help="GST state code (for QRMP 3B due dates)")
    c.add_argument("--holidays", help="YAML file with extra holidays")
    c.add_argument("--no-shift", action="store_true", help="Show statutory dates without weekend/holiday shift")
    c.add_argument("--ics", help="Write an .ics calendar file")
    c.add_argument("--rules", help="Custom due-date YAML")
    u = sub.add_parser("upcoming", help="Due dates in the next N days")
    u.add_argument("--days", type=int, default=30)
    u.add_argument("--category")
    a = p.parse_args(argv)

    try:
        if a.cmd == "info":
            d = to_date(a.date) if a.date else date.today()
            fy = FinancialYear.from_date(d)
            q = qrmp_info(d)
            print(f"Date:            {d:%d-%m-%Y}")
            print(f"Financial year:  {fy}  ({fy.start:%d-%m-%Y} to {fy.end:%d-%m-%Y})")
            if uses_tax_year(d):
                print(f"Tax year:        {income_tax_year_label(d)}  (Income-tax Act, 2025; same as the FY)")
            else:
                print(f"Assessment year: AY {fy.assessment_year}")
            print(f"FY / TDS quarter: Q{fy_quarter(d)}")
            print(f"GST period:      {gst_period(d)}")
            print(f"QRMP:            month {q.month_in_quarter} of Q{q.quarter}; quarterly return period "
                  f"{q.quarter_return_period}; IFF/PMT-06 {'yes' if q.files_iff else 'no (quarter-end month)'}")
            return 0
        cats = [x.strip() for x in a.category.split(",")] if a.category else None
        if a.cmd == "upcoming":
            items = upcoming(a.days, categories=cats)
        else:
            fy = FinancialYear.parse(a.fy) if a.fy else FinancialYear.from_date(date.today())
            hol = None
            if a.holidays:
                years = range(fy.start_year, fy.start_year + 3)
                hol = load_holidays(years=years) | load_holidays(a.holidays, years=years)
            items = build_calendar(fy, categories=cats, state_code=a.state, holidays=hol,
                                   shift="none" if a.no_shift else None, rules_path=a.rules)
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for ev in items:
        mark = f"  (statutory {ev.original_due_date:%d-%m-%Y})" if ev.shifted else ""
        print(f"{ev.due_date:%a %d-%m-%Y}  {ev.category:<11} {ev.name} - {ev.period}{mark}")
    if getattr(a, "ics", None):
        write_ics(a.ics, items)
        print(f"\n{len(items)} events written to {a.ics}")
    print("\nNote: verify every date with official notifications - due dates are often extended.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
