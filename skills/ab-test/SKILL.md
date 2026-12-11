---
name: ab-test
description: Plan, check and read out A/B tests and online experiments. Use whenever the user mentions an A/B test, experiment, split test, conversion lift, sample size, power, MDE, "is this significant", sample ratio mismatch, peeking, or asks whether to ship a variant, even if they never say "A/B". Covers pre-test power, SRM and validity checks, test choice, and an honest ship/no-ship readout.
---

# A/B test: plan, validate, read out

Most bad experiment calls come from skipping validity checks, not from the final p-value. Work in this order.

## 1. Before the test: size it
Run `scripts/abtest.py power --baseline 0.05 --mde 0.01 [--alpha 0.05 --power 0.8]` (proportions) or `--sd 12 --mde 1.5` (means). Report n per arm and the run time at their traffic. Ask for the decision the test serves: the MDE should be the smallest lift worth shipping, not the lift they hope for.

## 2. Validity first
- **SRM**: `scripts/abtest.py srm --counts 50210 49100 [--ratios 0.5 0.5]`. If p < 0.001, stop: the assignment or logging is broken and the effect estimate is not trustworthy. Say so before showing any lift.
- Check exposure vs assignment (analyze who was actually exposed), novelty/primacy over time, and that the metric definition matches the pre-registered one.
- Peeking: if they looked early and stopped on significance, the nominal p-value is wrong. Suggest a sequential method or fixed horizon.

## 3. Pick the test and run it
Proportions: two-proportion z-test (or Fisher when counts are small). Means: Welch t-test; for heavy tails use a bootstrap or winsorize with a stated rule. Ratio metrics (revenue per user): delta method or bootstrap by randomization unit. Always analyze at the randomization unit.

Run the numbers instead of eyeballing them:
- Counts only: `scripts/abtest.py prop --x1 500 --n1 10000 --x2 560 --n2 10000` (difference, CI, p) or `welch --m1 .. --s1 .. --n1 ..` from summary stats.
- Per-user file: `scripts/abtest.py file data.csv --group arm --metric revenue` (Welch); add `--pre revenue_prior` for **CUPED**, which uses the pre-experiment value of the metric to cut variance (often 20-50% fewer users needed, and it is unbiased because assignment is random); add `--den sessions` for a ratio metric with the delta-method variance.
- Report the CUPED variance reduction; if it is under ~5%, the covariate was not worth it. Multiple metrics or variants: state the correction used (Holm for a few, Benjamini-Hochberg for many) and name one primary metric.

## 4. Readout
Report effect size with a confidence interval, absolute and relative, then the guardrail metrics, then the decision. Use `references/readout-template.md`. Practical vs statistical significance: a CI that excludes zero but sits entirely below the MDE is not a ship signal.

Sequential looks: a fixed-horizon test must not be stopped early on a significant peek. If the team needs to monitor continuously, switch to an always-valid method (mSPRT) or alpha-spending and decide the rule before launch.

Do not claim a winner from an underpowered test; say "inconclusive, here is the n needed".
