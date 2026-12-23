<p align="center"><img src="assets/banner.svg" alt="ds-fleet: data science skills for Claude" width="100%"></p>

<p align="center">
<a href="LICENSE"><img alt="license MIT" src="https://img.shields.io/badge/license-MIT-0b6e69?style=flat-square"></a>
<img alt="version 0.1.0" src="https://img.shields.io/badge/version-0.3.0-5d6670?style=flat-square">
<img alt="skills 8" src="https://img.shields.io/badge/skills-11-5d6670?style=flat-square">
<img alt="dependencies none" src="https://img.shields.io/badge/script%20deps-stdlib%20only-5d6670?style=flat-square">
</p>

Eleven skills that make Claude do data science the careful way: validity checks before p-values, baselines before models, assumptions before causal claims, and a recommendation before the methods section.

## Install

```bash
claude plugin install ds-fleet --marketplace imparoj/claude-ds-fleet
```

Restart Claude Code, then describe your problem. Skills can trigger from what you ask, but Claude sometimes answers a plain question directly instead of loading one, so the plugin includes a hook that nudges it (see below). To be sure a skill and its scripts are used, name it: `use the ab-test skill on this`, or `/ds-fleet:ab-test`.

## What's inside

| Skill | Use it when you say | What it adds |
|---|---|---|
| `ab-test` | "is this A/B test significant?" | Power, SRM check, significance with CIs, CUPED, ratio metrics, readout template |
| `causal-inference` | "did the launch cause the drop?" | Design picker plus tested recipes for DiD, synthetic control, RDD, IV, IPW |
| `ml-workflow` | "my model is too good to be true" | Baseline-first order, leakage scan, grouped-CV pipeline template |
| `model-eval` | "how good is this model?" | AUC/AP/Brier with bootstrap CIs, ECE, cost-based threshold table |
| `forecasting` | "forecast next quarter" | Rolling-origin backtest vs naive and seasonal-naive, MASE, interval coverage |
| `metric-investigation` | "why did conversion drop?" | Rate vs mix decomposition by segment that sums exactly to the change |
| `cohort-retention` | "build me a retention table" | Cohort tables from raw events, Kaplan-Meier for churn with censoring |
| `segmentation` | "find customer segments" | k chosen by silhouette and stability, cluster profiles, validation outside the features |
| `data-profile` | "check this CSV before I use it" | Ragged rows, sentinels, mixed dates, case variants, id-like columns |
| `notebook-to-report` | "clean up this notebook" | Reproducibility lint, findings-first restructure, run-all verification |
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

Skills load only when their description matches, so the fleet costs almost nothing until needed. Scripts are plain Python standard library, tested in CI against reference values from scipy, scikit-learn and statsmodels. Reference recipes that need those libraries simulate a known effect and assert it is recovered.

## Example

A real run (`claude -p` with the plugin loaded, one attempt, not cherry-picked; the last two sections of the reply are omitted). Claude loaded `ds-fleet:ab-test`, then ran `abtest.py srm` and `abtest.py prop` itself.

> **You:** Variant B got 49,100 users and control got 50,210, split was supposed to be 50/50. B converts 5,300/49,100 vs 5,021/50,210 for control. Ship it?
>
> **Claude:** **Don't ship yet.** B looks like a winner, but the split is broken, so the lift can't be trusted until you know why.
>
> | Check | Result |
> |---|---|
> | Split (50,210 vs 49,100) | p = 0.0004, so very unlikely to be chance under a true 50/50 split |
> | Conversion | control 10.00%, B 10.79% |
> | Apparent lift | +0.79 pp (95% CI +0.42 to +1.17), or +7.9% relative, p = 0.00004 |
>
> The low conversion p-value doesn't rescue this. It assumes the two groups are comparable, and the split check says they may not be. If B is losing users who were unlikely to convert (slow devices, crashes, bounces before logging), its rate goes up without B being any better.
>
> **Where to look, in order:** assigned vs exposed counts; the gap split by day, browser, device and app version; bot filtering, deduplication and ramp changes.

<details><summary><b>Details per skill</b></summary>

**ab-test**: `scripts/abtest.py power|srm|prop|welch|file`. Sample size, chi-square SRM with arbitrary arm ratios, difference in proportions, Welch from summary stats, per-user files with optional CUPED (`--pre`) and delta-method ratio metrics (`--den`). Peeking and multiple-metric guidance.

**causal-inference**: assignment mechanism picks the design; each lists the assumption to test and the sensitivity check to report. `references/recipes.py` plants a known effect in simulated data for each design and asserts the recipe recovers it.

**ml-workflow**: frame, baseline, split, leak-audit, model, error analysis. `scripts/leakage_scan.py` screens a file; `references/pipeline_template.py` is a grouped-CV pipeline that also demonstrates a leak (0.90 AUC under random CV, 0.49 under grouped).

**model-eval**: `scripts/evalmetrics.py preds.csv`. Metrics checked against scikit-learn, bootstrap intervals, tie-safe ECE, threshold table with expected cost.

**forecasting**: `scripts/backtest.py`. Refuses blank or irregular series instead of silently shifting the seasonal lag; reports MASE and empirical interval coverage.

**metric-investigation**: validity first, then `scripts/decompose.py` splits a rate change into rate and mix effects per segment, exactly.

**cohort-retention**: `scripts/retention.py cohort|km`. Cohort tables and Kaplan-Meier (checked against statsmodels), with notes on immature cohorts and churn definitions.

**segmentation**: `references/recipe.py` chooses k by silhouette and subsample stability on planted clusters and builds the stakeholder profile table.

**data-profile**: `scripts/profile.py file.csv`. Ragged rows, duplicates, sentinels kept visible in the stats, mixed date formats, case/whitespace variants, id-like columns, outliers.

**notebook-to-report**: `scripts/nbcheck.py` lints for out-of-order cells, unseeded randomness, absolute paths and inline installs before the findings-first rewrite.

**stakeholder-readout**: recommendation, two or three numbers with comparisons, confidence in words, what would change the answer; includes a before/after example.

</details>

## Develop

```bash
python scripts/validate.py            # frontmatter, README/manifest drift, links, every script self-test
python scripts/validate.py --recipes  # also runs the numpy/scikit-learn recipes (pip install -r requirements-dev.txt)
```

Add a skill: create `skills/<name>/SKILL.md` with `name` matching the folder and a `description` that says what it does and the phrases that should trigger it. Description quality decides whether it fires, so write it like a search query matcher, not a tagline.

## Make Claude reach for the skills

Left alone, Claude sometimes answers a data science question from memory instead of loading a skill. How often depends on how you run it: in headless mode (`claude -p`), real prompts loaded the matching skill in 1 of 55 runs; in an interactive session it was far higher (4 of 7 on prompts the hook matches, hook off). So the plugin ships a small hook (`hooks/route.py`) that, when your prompt clearly looks like one of these tasks, adds a one-line reminder to load the matching skill. It is local regex only: no network, no logging, silent when nothing matches. Turn it off with `DS_FLEET_NO_ROUTE=1`.

**Headless** (`claude -p`), 4 runs per prompt, prompts the patterns had never seen:

| | Matching skill loaded |
|---|---|
| No hook | 1 of 55 runs |
| Hook, fresh prompts | 21 of 44 runs (48%) |
| Hook, 32 unrelated or conceptual prompts | 0 loaded (no false fires) |

**Interactive** (Claude Code in a terminal, one run per prompt, so treat as anecdotal): on 7 prompts the patterns match, the matching skill loaded in 4 with the hook off and 6 with it on (the hook added `ab-test` and `cohort-retention`); on 4 prompts the patterns don't match, 0 of 4 with the hook off; conceptual questions ("what does churn mean") loaded nothing in either setting. `ml-workflow` never loaded in either mode in that test, because the hook's patterns missed everyday ML phrasing; that is fixed in the unreleased changes (see CHANGELOG). So the hook's measured benefit is large in headless and automated use and modest in interactive use.

Where it falls short: it is keyword matching, so a request phrased in words the patterns don't cover is not nudged (`ab-test`, `causal-inference`, `ml-workflow`, `model-eval` and `forecasting` each missed all 4 runs on one fresh prompt). Name the skill when that happens: `use the ab-test skill`, or `/ds-fleet:ab-test`. Small tests, maintainer-written prompts.

Prefer no hook? A `CLAUDE.md` snippet also works (1 of 55 to 21 of 55 on the same prompts, but not for chat-only questions):

````markdown
## Data science skills

The ds-fleet plugin provides data science skills. For any task in these areas, invoke the matching skill with the Skill tool before answering, even if you could answer from memory, because each skill carries checks and scripts that catch mistakes:

- A/B tests, experiments, significance, sample size, SRM: `ds-fleet:ab-test`
- Effects of launches or policies without randomization: `ds-fleet:causal-inference`
- Building or debugging supervised models, leakage, CV: `ds-fleet:ml-workflow`
- Judging a model's metrics, calibration, thresholds: `ds-fleet:model-eval`
- Forecasts and time series: `ds-fleet:forecasting`
- Checking a data file for quality problems: `ds-fleet:data-profile`
- Why a metric moved: `ds-fleet:metric-investigation`
- Retention, churn, cohorts, survival: `ds-fleet:cohort-retention`
- Clustering and customer segments: `ds-fleet:segmentation`
- Turning a notebook into a report: `ds-fleet:notebook-to-report`
- Explaining results to non-technical stakeholders: `ds-fleet:stakeholder-readout`
````

## Measured results

Each case in `evals/` is run with and without the plugin by `claude plugin eval`. The honest summary: on the cases written so far, **no lift that survives more runs**.

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `model-eval` / `ci-calibration-threshold` | 10 | 1.00 | 1.00 |
| `ml-workflow` / `unnamed-leak-and-time-split` | 10 | 0.93 | 0.83 (+0.10, interval about ±0.13) |
| `ab-test` x2, `data-profile`, `metric-investigation`, `forecasting` x2, `cohort-retention` x2, `ml-workflow` (easy case) | 3 | tied or within noise | |

An early 3-run result showed `model-eval` at 1.00 against 0.67; it did not replicate at 10 runs, where both arms scored 1.00 on every grader. The one gap that may be real is the `ml-workflow` "report a modest held-out AUC" grader (7 of 10 with, 4 of 10 without), which 10 runs cannot confirm. In `cohort-retention` / `promo-cohort-looks-better`, one of three runs without the plugin endorsed a misleading comparison.

What the evals did find: a bug in `ml-workflow`'s leakage scanner, now fixed. Small samples and a small LLM judge, so treat all of this as a smoke test, not a benchmark. Reproduce with `claude plugin eval . --case 'ci-*' --allow-tools Write,Edit,Bash --scaffold`.

## Scope and limits

- Guidance and small helper scripts, not a statistics library. Heavy lifting uses whatever you have installed (pandas, statsmodels, scikit-learn).
- Community project, not affiliated with or endorsed by Anthropic.
- Trigger behavior is tuned by description wording; open an issue with the prompt that missed.
- Each skill with scripts ships eval cases in `evals/<skill>/` in the format `claude plugin eval` reads. They are prompts with graders, not published scores.

## License

MIT
