---
name: data-profile
description: Audit a data file for quality defects: ragged rows, duplicates, sentinel values like -1 or 9999, mixed date formats, case-variant categories, constant or id-like columns, extreme outliers. Use when the user shares a CSV or table and asks whether it is clean, what is wrong with it, or to check it before analysis or modeling. Produces ranked findings with evidence and proposed fixes, and never alters the data silently. For open-ended exploration of what the data shows, use an explore skill instead.
---

# Data profiling

Run `python scripts/profile.py path/to/file.csv` (stdlib only) for a fast per-column report: type guess, missing %, distinct count, min/max, and flags for ragged rows, duplicate rows, sentinel-like values (kept in the stats so you can see their effect), mixed date formats, categories that differ only by case or whitespace, id-like columns, and 3*IQR outliers. For large files or parquet, use pandas and apply the same checks.

Then look past the script output:
- **Keys**: is there a column set that should be unique? Count duplicate rows and duplicate keys separately.
- **Types**: numbers stored as text, dates in mixed formats, sentinel values (-1, 9999, "N/A", "unknown") masquerading as data.
- **Ranges and logic**: negative quantities, end before start, percentages over 100, future dates.
- **Distributions**: heavy tails, spikes at round numbers, an abrupt change in volume or null rate over time (often a pipeline change).
- **Joins**: row counts before and after, unmatched keys, fan-out.

Output a short findings list ranked by impact on the intended analysis, each with evidence (counts, example rows) and a proposed fix. Do not drop or impute silently: write the cleaning as a documented step and report how many rows it touches. Ask what the data will be used for if that changes which problems matter.
