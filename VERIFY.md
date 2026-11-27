# Items to verify against official sources

Every rule in `src/india_fy/data/due_dates.yaml` carries a `source`; please check
each against the current CBIC / CBDT / EPFO / ESIC notifications and update
`last_verified`.

| # | Item | Rule id | Why unsure |
|---|------|---------|-----------|
| 1 | GSTR-1 monthly 11th; QRMP quarterly 13th; IFF 13th | `gstr1_monthly`, `gstr1_qrmp`, `iff` | Confirm no change in 2025-26 |
| 2 | GSTR-3B monthly 20th; QRMP 22nd (category A) / 24th (category B) and the state lists | `gstr3b_*`, `state_groups` | State grouping from Notification 82/2020-CT; Ladakh (38), Other Territory (97) placement uncertain |
| 3 | PMT-06 25th; CMP-08 18th; GSTR-4 30 April | `pmt06`, `cmp08`, `gstr4` | |
| 4 | GSTR-9 / 9C due 31 December | `gstr9`, `gstr9c` | Often extended; GSTR-9 optional below ₹2 crore |
| 5 | TDS deposit 7th; March deductions 30 April (government deductors: same day if without challan) | `tds_payment` | Government deductor rules not modelled |
| 6 | TDS returns 31 Jul / 31 Oct / 31 Jan / 31 May; TCS 15 Jul / 15 Oct / 15 Jan / 15 May | `tds_return_24q_26q`, `tcs_return_27eq` | Confirm 27Q same as 24Q/26Q |
| 7 | Form 16A 15 days after return due date; Form 16 15 June | `form16a`, `form16` | |
| 8 | PF and ESI 15th of following month (no grace period) | `pf_ecr`, `esi_contribution` | |
| 9 | Advance tax 15 Jun / 15 Sep / 15 Dec / 15 Mar with 15/45/75/100% | `advance_tax` | |
| 10 | ITR 31 July (non-audit), 31 October (audit); tax audit report 30 September | `itr_*`, `tax_audit_report` | Transfer-pricing cases (30 Nov) not included; Income-tax Act 2025 (from 01-Apr-2026) may renumber sections |
| 11 | Weekend = Saturday + Sunday; shifting to next working day | `settings` | Legal effect of holidays differs by law (General Clauses Act Sec 10); treat shifted dates as guidance |
| 11a | Income-tax Act, 2025 from **01-Apr-2026**: "tax year" (= FY) replaces assessment year; labels "Tax year 2026-27" from that date, "AY …" before | `data/tax_law.yaml`, `periods.income_tax_year_label` | Confirm the cut-over date and the definition; section numbers not recorded | Income-tax Act, 2025 |
| 11b | ITR / tax-audit / advance-tax due dates for tax year 2026-27 under the new Act | `due_dates.yaml` | Rules were written for the 1961 Act; new Act may change dates/forms | Income-tax Act 2025 and Rules |
| 12a | **Example 2026 holidays** (Holi 04-Mar, Id-ul-Fitr 21-Mar, Ram Navami 26-Mar, Mahavir Jayanti 31-Mar, Good Friday 03-Apr, Buddha Purnima 01-May, Bakrid 27-May, Muharram 26-Jun, Milad-un-Nabi 26-Aug, Janmashtami 04-Sep, Dussehra 20-Oct, Diwali 08-Nov, Guru Nanak Jayanti 24-Nov, Christmas 25-Dec) | `examples/holidays_2026.yaml` | Lunar-calendar dates not taken from the official list; all marked `verify: true` | DoPT holiday OM for 2026 |
| 12 | National holidays 26 Jan, 15 Aug, 2 Oct only | `data/holidays.yaml` | Add gazetted/state holidays yourself |
