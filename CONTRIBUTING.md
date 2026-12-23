# Contributing

Small, evidence-backed changes are the easiest to merge.

## Setup

```bash
pip install -r requirements-dev.txt
python scripts/validate.py --recipes   # what CI runs
```

`validate.py` checks manifests, skill frontmatter, README coverage, that every script passes `--selftest`, and that the routing hook's self-test passes.

## Report a trigger miss

The most useful issue: a prompt where a skill should have loaded and did not (or loaded wrongly). Use the "Trigger miss" issue template and include the exact prompt, which skill you expected, and whether you used the plugin hook. Fixes go in a skill's `description` or in `hooks/route.py` (add the prompt to the self-test).

## Change or add a skill

- A skill is `skills/<name>/SKILL.md` (frontmatter `name`, `description`; under 500 lines) plus optional `scripts/` and `references/`.
- Scripts are stdlib-only and carry a `--selftest` whose expected values come from an independent reference (scipy, scikit-learn, statsmodels), not from the script itself.
- Add the skill to the README table and the skill count; the validator checks this.
- Add an eval case under `evals/<skill>/<case>/` (`prompt.md`, `case.yaml`, `graders/`, optional `files/`). Run it with `claude plugin eval . --trust-plugin --scaffold --no-publish --allow-tools Write,Edit,Bash --case <name>` (real, billed model runs).

## Claims need numbers

Do not add performance claims to the README without runs behind them. A 3-run result in this repo already failed to replicate at 10 runs; report the run count and the with/without scores.
