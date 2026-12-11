# Changelog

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
