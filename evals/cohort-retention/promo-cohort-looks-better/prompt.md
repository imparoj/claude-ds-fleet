---
tags: [ds-fleet]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

subs.csv has user_id, signup_date, cancel_date (blank = still subscribed; pulled 2024-12-31) and channel (promo = our November discount campaign, organic = everyone else). Marketing says the promo users cancel less, 39% cancelled vs 73% for organic, so we should expand the promo. Is that right?

Input files: subs.csv
