---
tags: [ds-fleet]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

preds.csv has my fraud model's labels (y) and predicted probabilities (score). A missed fraud costs 5x a false alarm. Is the model good, are the probabilities trustworthy, and what threshold should I use?

Input files: preds.csv
