<p align="center"><img src="assets/banner.svg" alt="ds-fleet: data science skills for Claude" width="100%"></p>

<p align="center">
<a href="LICENSE"><img alt="license MIT" src="https://img.shields.io/badge/license-MIT-0b6e69?style=flat-square"></a>
<img alt="version 0.1.0" src="https://img.shields.io/badge/version-0.1.0-5d6670?style=flat-square">
<img alt="skills 8" src="https://img.shields.io/badge/skills-8-5d6670?style=flat-square">
<img alt="dependencies none" src="https://img.shields.io/badge/script%20deps-stdlib%20only-5d6670?style=flat-square">
</p>

Eight skills that make Claude do data science the careful way: validity checks before p-values, baselines before models, assumptions before causal claims, and a recommendation before the methods section.

## Install

```bash
claude plugin install ds-fleet --marketplace imparoj/claude-ds-fleet
```

Restart Claude Code, then just describe your problem. The skills trigger from what you ask; you don't need to name them.

## What's inside

| Skill | Use it when you say | What it adds |
|---|---|---|
| `ab-test` | "is this A/B test significant?" | Power calculator, SRM check, test choice, readout template |
| `causal-inference` | "did the launch cause the drop?" | Design picker (DiD, synthetic control, RDD, IV, weighting) with assumption checks |
| `ml-workflow` | "my model is too good to be true" | Baseline-first order, leakage audit, deployment-matched splits |
| `model-eval` | "how good is this model?" | CIs on metrics, calibration, threshold by cost, slice analysis |
| `forecasting` | "forecast next quarter" | Rolling-origin backtest against naive and seasonal-naive |
| `data-profile` | "check this CSV before I use it" | Column profiler, sentinel and duplicate detection, ranked findings |
| `notebook-to-report` | "clean up this notebook" | Restructure around findings, verify it reruns end to end |
| `stakeholder-readout` | "how do I explain this to my VP?" | Recommendation-first one-pager, plain-language uncertainty |

## How it works

```mermaid
flowchart LR
  A[Your question] --> B{Skill description matches?}
  B -->|yes| C[SKILL.md workflow loads]
  C --> D[Checks run first<br/>SRM · leakage · assumptions · baselines]
  D --> E[Scripts do the arithmetic]
  E --> F[Result with uncertainty and caveats]
  B -->|no| G[Normal Claude]
```

Skills load only when their description matches, so the fleet costs almost nothing until needed. Scripts are plain Python standard library, tested in CI.

## Example

An illustrative session. The numbers in the script output are real; run it yourself.

> **You:** Variant B got 49,100 users and control got 50,210, split was supposed to be 50/50. B converts 0.4 points higher. Ship it?
>
> **Claude** runs `abtest.py srm --counts 50210 49100`:
> ```
> chi2=12.41 p=0.000428 -> SRM: do not trust results
> ```
> Don't ship yet. A split this uneven is very unlikely by chance, so assignment or logging is broken and the 0.4-point lift can't be trusted. Check for bot filtering, redirect drop-off in B, or a logging gap before reading the metric.

<details><summary><b>Details per skill</b></summary>

**ab-test**: `scripts/abtest.py power|srm|selftest`. Sample size for proportions and means, chi-square SRM with arbitrary arm ratios. Guidance on peeking, multiple metrics, ratio metrics.

**causal-inference**: assignment mechanism determines the design; each design lists the assumption to test and the sensitivity check to report. Pushes staggered adoption toward modern estimators.

**ml-workflow**: frame, baseline, split, leak-audit, model, error analysis. `references/leakage-audit.md` is a checklist you can use alone.

**model-eval**: metric from the decision, bootstrap intervals (paired for model comparison), reliability curves, cost-based threshold, slices with a minimum-n rule.

**forecasting**: `scripts/backtest.py` runs rolling-origin naive and seasonal-naive. Any fancier model must beat it on the same folds.

**data-profile**: `scripts/profile.py file.csv`. Missingness, constants, near-unique text, numeric outliers, sentinel values, duplicate rows.

**notebook-to-report**: findings first, one setup cell, fixed seeds, restart-and-run-all verification, changelog of what was removed.

**stakeholder-readout**: recommendation, two or three numbers with comparisons, confidence in words, what would change the answer.

</details>

## Develop

```bash
python scripts/validate.py   # frontmatter checks + every script's self-test
```

Add a skill: create `skills/<name>/SKILL.md` with `name` matching the folder and a `description` that says what it does and the phrases that should trigger it. Description quality decides whether it fires, so write it like a search query matcher, not a tagline.

## Scope and limits

- Guidance and small helper scripts, not a statistics library. Heavy lifting uses whatever you have installed (pandas, statsmodels, scikit-learn).
- Community project, not affiliated with or endorsed by Anthropic.
- Trigger behavior is tuned by description wording; open an issue with the prompt that missed.

## License

MIT
