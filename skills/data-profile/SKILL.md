---
name: data-profile
description: Profile a dataset and flag data quality problems before analysis or modeling. Use when the user shares a CSV, table or dataframe and says check it, clean it, what's in here, is this data okay, find issues, or before any analysis of unfamiliar data. Reports missingness, duplicates, type problems, constant and high-cardinality columns, outliers, and suspicious values, then proposes fixes without silently altering the data.
---

# Data profiling

Run `python scripts/profile.py path/to/file.csv` (stdlib only) for a fast per-column report: type guess, missing %, distinct count, min/max, and flags. For large files or parquet, use pandas and apply the same checks.

Then look past the script output:
- **Keys**: is there a column set that should be unique? Count duplicate rows and duplicate keys separately.
- **Types**: numbers stored as text, dates in mixed formats, sentinel values (-1, 9999, "N/A", "unknown") masquerading as data.
- **Ranges and logic**: negative quantities, end before start, percentages over 100, future dates.
- **Distributions**: heavy tails, spikes at round numbers, an abrupt change in volume or null rate over time (often a pipeline change).
- **Joins**: row counts before and after, unmatched keys, fan-out.

Output a short findings list ranked by impact on the intended analysis, each with evidence (counts, example rows) and a proposed fix. Do not drop or impute silently: write the cleaning as a documented step and report how many rows it touches. Ask what the data will be used for if that changes which problems matter.
