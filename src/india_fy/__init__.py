"""india-fy: Indian FY/AY, quarters, GST periods, QRMP and compliance due-date calendars."""

__version__ = "0.1.0"

from .calendar import DueDate, build_calendar, calendar_between, load_holidays, load_rules, shift_date, upcoming
from .ics import to_ics, write_ics
from .periods import (
    FinancialYear,
    QRMPInfo,
    ay_from_date,
    fy_from_date,
    fy_quarter,
    gst_fy_label,
    gst_period,
    income_tax_year_label,
    parse_gst_period,
    qrmp_info,
    tax_year_from_date,
    tds_quarter,
    uses_tax_year,
)

__all__ = [
    "__version__",
    "DueDate",
    "FinancialYear",
    "QRMPInfo",
    "ay_from_date",
    "build_calendar",
    "calendar_between",
    "fy_from_date",
    "fy_quarter",
    "gst_fy_label",
    "gst_period",
    "income_tax_year_label",
    "tax_year_from_date",
    "uses_tax_year",
    "load_holidays",
    "load_rules",
    "parse_gst_period",
    "qrmp_info",
    "shift_date",
    "tds_quarter",
    "to_ics",
    "upcoming",
    "write_ics",
]
