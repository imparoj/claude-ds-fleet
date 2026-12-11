---
name: causal-inference
description: Estimate causal effects from observational or quasi-experimental data. Use when the user asks "did X cause Y", about the impact of a launch, policy, price change or campaign without a randomized test, or mentions difference-in-differences, synthetic control, regression discontinuity, instrumental variables, propensity scores, matching, confounding, or counterfactuals. Picks the design, tests its assumptions, and reports the effect with honest uncertainty.
---

# Causal inference from non-randomized data

State the causal question as a contrast first: treated vs what counterfactual, over what window, for which population (ATE, ATT, or LATE). The design follows from how treatment was assigned, so ask that before touching a model.

| How treatment was assigned | Design | Key assumption to test |
|---|---|---|
| Rollout to some units at a date, others untreated | Difference-in-differences | Parallel pre-trends: plot them, run an event-study with leads; leads near zero |
| One treated unit or region, many donors | Synthetic control | Good pre-period fit; placebo-in-space and in-time tests |
| Cutoff on a score (age, threshold) | Regression discontinuity | No manipulation of the running variable (density test); smooth covariates at the cutoff; bandwidth sensitivity |
| Random nudge that shifts uptake | Instrumental variables | Relevance (first-stage F > 10), exclusion restriction (argue it in words) |
| Selection on observed covariates only | Propensity weighting / matching / doubly robust | Overlap (check propensity histogram), balance after weighting (SMD < 0.1); unobserved confounding remains |

## Workflow
1. Draw the assumed causal graph in plain text: treatment, outcome, confounders, mediators, colliders. Do not adjust for mediators or colliders.
2. Choose the design from the table. If none fits, say the effect is not identified and what data would fix it.
3. Run the assumption checks before reading the estimate, and report them.
4. Estimate with clustered standard errors at the assignment level (staggered adoption: use a modern estimator such as Callaway-Sant'Anna rather than two-way fixed effects).
5. Sensitivity: placebo outcomes, alternate windows, leave-one-out donors, and for selection-on-observables an E-value or Rosenbaum-style bounds.
6. Write the claim at the strength the design supports: "consistent with an effect of X under parallel trends" beats "caused".

`references/recipes.py` has tested code for DiD (clustered SEs), event-study leads, synthetic control weights, local-linear RDD, inverse-propensity weighting, and 2SLS; it simulates a known effect for each and asserts recovery, so copy from it rather than writing from memory. For IV standard errors use `linearmodels`; for staggered DiD use `pyfixest` or `csdid`. `references/checklist.md` is the pre-estimate checklist.
