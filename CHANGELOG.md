# Changelog

## Unreleased
- **Fixed the segmentation slowness.** Cause: scikit-learn's default OpenMP threads oversubscribe a shared or capped CPU. `choose_k` took about 3 s on an idle machine and more than 200 s under load (0.7 s with `OMP_NUM_THREADS=1` in the same conditions); the model ran it several times, so runs hit the 900 s eval limit. `recipe.py` now runs single-threaded (`threadpoolctl`, shipped with scikit-learn), and `SKILL.md` tells users to do the same in their own clustering code. Re-run of `segmentation/no-real-segments`, 4 runs per arm: with-plugin runs took 46 to 57 s (was 784 to 916 s), no timeouts, score 1.00 in both arms.
- **Searched for a case with a real lift; found none.** Three new trap cases, 4 runs per arm: `ab-test/session-rows-user-randomized` (user-randomized test, session-level rows; 1.00 vs 1.00), `causal-inference/pre-trend-breaks-did` (diverging pre-trend, zero true effect; 1.00 vs 1.00), `segmentation/no-real-segments` (structureless data; with 0.81, without 1.00). The model catches clustering, pre-trends and structureless data on its own. In the segmentation case one with-plugin run timed out at 900s (a second ran 908s) before answering, so the skill's stability workflow may be too slow for a default run; not investigated yet.
- **`model-eval` +0.33 did not replicate.** At 10 runs per arm both arms scored 1.00 on all four graders (delta 0, cost about $3.60). The README's measured-example section is rewritten around the 10-run results; the earlier 3-run figure was noise.
- **Harder eval cases** (3 runs per arm): `cohort-retention/promo-cohort-looks-better` (with 1.00, without 0.92, delta +0.08: a baseline run endorsed the misleading "39% vs 73% cancelled"), `ml-workflow/unnamed-leak-and-time-split`, `forecasting/fancy-model-does-not-beat-naive` (1.00 in both arms, no lift).
- **Fix found by the ml-workflow case:** with the skill loaded, all 3 runs shipped a ~0.97 AUC built on a leaking `days_since_login` (score 0.25 against 0.50 without; delta -0.25), because `leakage_scan.py` only flagged correlation above 0.95. It now also flags any numeric feature that alone reaches AUC 0.85 on a binary target. After the fix: with 0.50, without 0.33 (delta +0.17). Both arms still fail the "report a modest AUC" grader, and 3 runs is too few to call the delta real.
- **10-run check of that case** (10 runs per arm, after the scanner fix): with 0.925, without 0.825, delta +0.10 with a 95% interval of about +/-0.13, so not distinguishable from zero. Leak flagged in 10/10 runs with the skill and 9/10 without; the "modest AUC" grader passed 7/10 with and 4/10 without. The earlier 3-run figures (0.50 vs 0.33, and the -0.25 before the fix) were mostly noise, so the scanner fix is untested as a cause of any change.
- **Evals for `forecasting`, `cohort-retention`, `ml-workflow`** (one case each, 4 graders plus a `tool_used: Skill` indicator). Result, 3 runs per arm: the skill loaded in 9 of 9 with-plugin runs, and both arms scored 1.00 on all three (delta 0). These cases confirm the skills load and the answers are sound, but they do not show a lift: the model already does these tasks well unprompted. Harder cases are needed to separate the arms.
- **Hook: `ml-workflow` patterns.** Diagnosis: the hook matched only 3 of 7 everyday ML prompts, and "predict churn" was misrouted to `cohort-retention`. When the hook did fire on a chat-only question, Claude sometimes answered directly, which is its call. Broadened the ML patterns (model building, split/validation strategy, imbalance, imputing before split, model choice, SMOTE, holdout/CV gaps) and stopped "predicts churn" matching retention. Match rate on unseen ML prompts was 6 of 8, then 3 of 8 on a second batch; the second batch was then used to tune, so only those two figures are unbiased. End to end, `ml-workflow` loaded in 4 of 6 headless runs on prompts it previously missed. 0 false fires on the negative set, 3 new negatives added to the self-test.

## 0.3.0
- **Routing hook** (`hooks/route.py`): reminds Claude to load the matching skill when a prompt clearly fits one. Headless test: matching skill loaded in 21 of 44 runs on prompts the patterns had not seen (1 of 55 without), 0 false fires on 32 unrelated prompts. Opt out with `DS_FLEET_NO_ROUTE=1`.
- Interactive-session test added to the README: skills load far more readily than in headless mode, so the hook's gain there is modest (6 of 7 vs 4 of 7 matched prompts, one run each).
- README: how to invoke skills explicitly (`/ds-fleet:<name>`, verified), measured `model-eval` example, `CLAUDE.md` alternative.
- Evals moved to repo-root `evals/` so `claude plugin eval` can run them.

## 0.2.0
- **New skills**: `metric-investigation`, `cohort-retention`, `segmentation`.
- **ab-test**: significance tests with CIs (`prop`, `welch`, `file`), CUPED, delta-method ratio metrics, sequential-testing guidance. Self-test values now come from scipy, not from the script itself. Invalid inputs (baseline + mde >= 1) give a clear error instead of a math error.
- **causal-inference**: tested recipes for DiD, event study, synthetic control, RDD, IPW, 2SLS, each recovering a planted effect.
- **ml-workflow**: `leakage_scan.py` and a grouped-CV pipeline template.
- **model-eval**: `evalmetrics.py` with bootstrap CIs, tie-safe ECE and a cost-based threshold table, checked against scikit-learn.
- **forecasting**: MASE and interval coverage; now refuses blank values and irregular dates instead of silently dropping them (which shifted the seasonal lag).
- **data-profile**: fixed a crash on rows with extra fields; sentinels such as -1 and 9999 now stay in the stats and are flagged; added date-format, case-variant and numeric-id checks; description narrowed so it does not compete with general data exploration.
- **notebook-to-report**: `nbcheck.py` reproducibility lint.
- **stakeholder-readout**: before/after example.
- **Repo**: validator checks README and manifest drift, bundled-file links and eval structure; CI runs the recipes; eval cases for five skills.

## 0.1.0
- Initial eight skills.
