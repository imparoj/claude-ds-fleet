---
tags: [ds-fleet]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

weekly_orders.csv has two years of weekly order counts (week, orders). I fit a seasonal Holt-Winters model and the in-sample R² is 0.96, so I think we can use it to plan next quarter's staffing. Can you forecast the next 13 weeks and tell me whether to trust it?

Input files: weekly_orders.csv
