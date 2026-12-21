---
tags: [ds-fleet]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

accounts.csv has one row per account per month (account_id, month, tenure, plan, seats, tickets_30d, days_since_login, churned_next_3m). I want a model that flags accounts likely to churn in the next 3 months so CS can call them. Build it and tell me how well it will work when we use it next quarter.

Input files: accounts.csv
