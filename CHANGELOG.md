# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[SemVer](https://semver.org/).

## [Unreleased]

### Added
- Income-tax Act, 2025 "tax year": `income_tax_year_label()` returns "Tax year 2026-27"
  for dates from 01-Apr-2026 and "AY …" before; `tax_year_from_date()`, `uses_tax_year()`,
  `FinancialYear.tax_year` / `.income_tax_year_label`. Cut-over date in `data/tax_law.yaml`.
  `india-fy info` prints the tax year for new-Act dates. `ay_from_date` is unchanged.
- `examples/holidays_2026.yaml`: major 2026 gazetted holidays (all marked `verify`),
  usable with `--holidays`.

## [0.1.0] - 2026-11-27

### Added
- `FinancialYear`, `fy_from_date`, `ay_from_date`, FY/TDS quarters.
- GST period codes (`gst_period`, `parse_gst_period`) and `qrmp_info`.
- YAML due-date rules (GST, TDS/TCS, PF, ESI, advance tax, ITR) with sources.
- `build_calendar`, `calendar_between`, `upcoming` with weekend/holiday shifting.
- `.ics` export and `india-fy` CLI.
