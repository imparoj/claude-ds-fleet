---
name: model-eval
description: Evaluate a trained model beyond a single headline metric. Use when the user asks if a model is good, how to pick a threshold, whether probabilities are calibrated, wants a confusion matrix, ROC/PR curves, error analysis by segment, fairness slices, or to compare two models, or shares predictions and labels and asks how it performs. Covers metric choice, calibration, threshold selection, slice analysis, and uncertainty on the metric.
---

# Model evaluation

A single AUC hides who the model fails and whether its scores can be used as probabilities. Given predictions and labels (or a model and a holdout), do this:

1. **Pick metrics from the decision**: PR-AUC and recall at fixed precision for rare positives; log loss or Brier when probabilities are used; MAE/RMSE/quantile loss for regression, matching the cost of over vs under prediction. Say why each.
2. **Uncertainty**: bootstrap the metric (resample at the entity level if rows repeat) and report an interval. When comparing models, bootstrap the paired difference; "0.01 better" inside the noise is a tie.
3. **Calibration**: reliability curve with at least 10 quantile bins, expected calibration error, Brier. If miscalibrated and probabilities matter, recalibrate on a separate split (isotonic or Platt) and recheck.
4. **Threshold**: choose by expected cost or a stated constraint (precision floor, review capacity), not the default 0.5. Show the metric-vs-threshold table.
5. **Slices**: compute the metric by key segments (segment, cohort, time period, data source). Flag slices with n < 100 as unreliable instead of ranking them. Report the worst slice next to the average.
6. **Errors**: sample 20 of the worst false positives and false negatives and look for patterns the metrics cannot show.
7. **Drift**: compare score and feature distributions between train and recent data (PSI or KS) if the model is live.

Use scikit-learn directly; no custom code is needed for most of this. Output a short table: metric with CI, calibration verdict, chosen threshold with its cost, worst slices, and one recommendation.
