---
tags: [ds-fleet]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

train.csv is monthly snapshots of customers (customer_id, month, tenure, plan, monthly_spend, support_tickets, cancel_reason, churned). Build a churn model and tell me how well it will do on new customers.

Input files: train.csv
