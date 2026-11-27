# india-fy

> Everything date-related in Indian accounting: **FY / AY** from any date, FY and **TDS quarters**, **GST period codes** (`042025`), **QRMP** mapping, and a **compliance due-date calendar** (GST, TDS/TCS, PF, ESI, advance tax, ITR) from an editable YAML file, with weekend/holiday shifting and **.ics export** for Google/Outlook calendars.

[![CI](https://github.com/Rihu20/india-fy/actions/workflows/ci.yml/badge.svg)](https://github.com/Rihu20/india-fy/actions)
![Python](https://img.shields.io/badge/python-3.9%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

## Install

```bash
pip install india-fy
```

## Usage

### 1. FY, AY and tax year

From **1 April 2026** the Income-tax Act, 2025 replaces "assessment year" with
**tax year**, which is the financial year itself.

```python
from india_fy import fy_from_date, ay_from_date, income_tax_year_label, FinancialYear

fy_from_date("2025-06-15")            # '2025-26'
income_tax_year_label("2025-06-15")   # 'AY 2026-27'        (Income-tax Act, 1961)
income_tax_year_label("2026-06-15")   # 'Tax year 2026-27'  (Income-tax Act, 2025)
ay_from_date("2025-06-15")            # '2026-27'  (kept for backward compatibility)
fy = FinancialYear.parse("FY26")  # also '2025-26', '2526', 2025
fy.start, fy.end                  # (date(2025, 4, 1), date(2026, 3, 31))
fy.quarter_range(3)               # (date(2025, 10, 1), date(2025, 12, 31))
```

### 2. Quarters and GST periods

```python
from india_fy import fy_quarter, tds_quarter, gst_period, parse_gst_period

fy_quarter("2026-02-10")    # 4
tds_quarter("2025-08-01")   # 'Q2'
gst_period("2025-04-05")    # '042025'
parse_gst_period("022024")  # (date(2024, 2, 1), date(2024, 2, 29))
```

### 3. QRMP mapping

```python
from india_fy import qrmp_info

q = qrmp_info("2025-05-10")
q.quarter, q.month_in_quarter, q.quarter_return_period   # (1, 2, '062025')
q.files_iff, q.pays_pmt06                                # (True, True)
```

### 4. Compliance calendar

```python
from india_fy import build_calendar

for d in build_calendar("2025-26", categories=["GST", "TDS"], state_code="27"):
    flag = f" (statutory {d.original_due_date})" if d.shifted else ""
    print(d.due_date, d.name, d.period, flag)
```

### 5. Holidays, no-shift, upcoming

```python
from india_fy import load_holidays, upcoming

hol = load_holidays() | load_holidays("my_state_holidays_2025.yaml", years=[2025, 2026])
cal = build_calendar("2025-26", holidays=hol)                # next working day
statutory = build_calendar("2025-26", shift="none")          # exact statutory dates
soon = upcoming(days=15, categories=["GST"])
```

An example holiday file with major 2026 gazetted holidays (Holi, Good Friday, Diwali,
Christmas, …) is in [`examples/holidays_2026.yaml`](examples/holidays_2026.yaml).
Every date is marked `verify: true`; check them against the official 2026 list first.

```bash
india-fy calendar --fy 2026-27 --holidays examples/holidays_2026.yaml
```

### 6. Export to Google Calendar / Outlook (.ics)

```python
from india_fy import write_ics
write_ics("compliance_2025-26.ics", build_calendar("2025-26"), alarm_days_before=3)
```

### 7. Command line

```bash
india-fy info 2025-06-15
india-fy calendar --fy 2025-26 --category GST,TDS --state 27 --ics gst_tds.ics
india-fy calendar --fy 2025-26 --no-shift --holidays my_holidays.yaml
india-fy upcoming --days 30
```

## The YAML rule file

`src/india_fy/data/due_dates.yaml` holds every due date with its `source` and
`last_verified`. Rule types: `monthly`, `quarterly`, `qrmp_month` (months 1–2 of a
quarter), `annual` (first date after the FY ends) and `fixed` (dates inside the FY),
with per-month/quarter `exceptions` (e.g. TDS for March due 30 April). Copy it, edit
it and pass `rules_path=` / `--rules` to use your own.

> ⚠️ **Statutory due dates do not move automatically** for weekends or holidays, and
> CBIC/CBDT frequently extend them by notification. Shifting to the next working day
> is a planning aid (the original date is always kept as `original_due_date`).
> See [VERIFY.md](VERIFY.md).

## हिंदी सारांश

`india-fy` किसी भी तारीख़ से वित्त वर्ष (FY) और आकलन वर्ष (AY), FY/TDS तिमाही,
GST पीरियड कोड (042025) और QRMP की जानकारी देता है। YAML फ़ाइल से GST, TDS, PF/ESI,
एडवांस टैक्स और ITR की ड्यू-डेट का कैलेंडर बनाता है — शनिवार/रविवार/छुट्टी होने पर
अगले कार्य-दिवस पर खिसका कर — और उसे .ics फ़ाइल में निकाल कर Google/Outlook कैलेंडर में
डाल सकते हैं।

## Contributing

Due dates change every year — PRs updating `due_dates.yaml` (with the notification
number) or adding state holiday files are very welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md) and [GOOD_FIRST_ISSUES.md](GOOD_FIRST_ISSUES.md).

## License

MIT © Himanshu Dhyani
