---
tags: [ds-fleet]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

stores.csv is weekly sales for 60 stores (store, week, treated, post, sales). 30 stores got a new loyalty program in week 26 (post = 1 from week 26). Run a difference-in-differences and tell me what the program did to sales.

Input files: stores.csv
