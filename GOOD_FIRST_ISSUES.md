# Good First Issues

1. **State holiday files** — add `holidays/<state>_<year>.yaml` (e.g.
   `maharashtra_2026.yaml`) from the state gazette and a `--state-holidays` option.

2. **Professional tax rules** — PT due dates differ by state; add rules with a
   `states:` filter for Maharashtra, Karnataka, West Bengal, etc.

3. **Extension overrides** — an `overrides.yaml` (`{id, period, new_date, notification}`)
   to apply notified extensions on top of the regular rules.

4. **ROC/MCA dates** — AOC-4, MGT-7, DIR-3 KYC, DPT-3 rules (category `MCA`).

5. **Markdown/Excel export** — `to_markdown(events)` and `to_excel(events, path)`
   (openpyxl optional) for sharing with clients.
