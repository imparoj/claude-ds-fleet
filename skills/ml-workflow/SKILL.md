---
name: ml-workflow
description: Structure supervised machine learning work so results are trustworthy. Use when the user is building, tuning or debugging a predictive model, mentions train/test split, cross-validation, leakage, feature engineering, class imbalance, hyperparameter tuning, "my model is too good", baselines, or asks which model to use for tabular data. Enforces baseline-first, leakage audit, correct CV, and error analysis before tuning.
---

# Supervised ML workflow

Skipping the baseline and the leakage audit is how a 0.99 AUC ships and then fails in production. Follow this order and say what you checked.

1. **Frame**: prediction target, decision it drives, the metric that matches that decision, and the time at which a prediction is made. Everything known only after that time is off limits as a feature.
2. **Baseline**: majority class or mean, then a simple model (regularized linear, or shallow gradient boosting with defaults). Any later gain is measured against these, not against zero.
3. **Split to match deployment**: random for iid data; grouped when the same entity repeats (`GroupKFold`); time-ordered when predicting the future (no shuffling; train strictly before validation). Fit every preprocessing step (imputation, scaling, target encoding) inside the fold via a `Pipeline`.
4. **Leakage audit** before modeling: run `python scripts/leakage_scan.py train.csv --target y [--test test.csv]` for a quick screen (features that track the target or alone reach AUC 0.85 on a binary target, outcome-like column names, train/test row overlap), then the manual list in `references/leakage-audit.md`. A suspiciously strong single feature is a leak until shown otherwise.
5. **Model**: start with gradient boosting for tabular data, tune a few parameters with a budget, keep a held-out test set untouched until the end and use it once.
6. **Imbalance**: prefer proper scoring and threshold choice over resampling; if you resample, do it inside the training fold only.
7. **Error analysis**: inspect worst residuals, slice by key segments, and check calibration (hand off to the `model-eval` skill).
8. **Report**: baseline vs model on the same split, uncertainty across folds, what was tried, and the known limits. Save seed, data version and the exact pipeline.

`references/pipeline_template.py` is a tested leakage-safe starting point (in-pipeline preprocessing, grouped CV, dummy baseline) and demonstrates why an entity-id feature looks great under random CV (0.90 AUC) and useless under grouped CV (0.49).

Keep code in a script or pipeline object, not scattered notebook cells, so the result reproduces.
