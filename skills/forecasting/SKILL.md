---
name: forecasting
description: Build and validate time series forecasts. Use when the user wants to forecast, predict next quarter or next weeks of a metric, project demand or revenue, asks about seasonality, trend, ARIMA, ETS, Prophet, backtesting, or whether a forecast is any good. Always benchmarks against naive and seasonal-naive baselines with rolling-origin backtests before recommending any model.
---

# Time series forecasting

A fancy model that cannot beat "same as last year" is not worth shipping. Start with the baselines and make them the bar.

1. **Look first**: plot the series, check frequency gaps, outliers, level shifts, holidays and structural breaks. Decide the horizon from the decision it supports.
2. **Baselines**: run `python scripts/backtest.py series.csv --value y --season 7 --horizon 14` (stdlib). It runs a rolling-origin backtest of naive and seasonal-naive and prints MAE, MAE relative to naive, MASE, and the empirical coverage of a seasonal-naive 80% interval. Add `--date day` so it refuses irregular or unordered dates; it also refuses blank values, because silently dropping them would shift the seasonal lag. MASE below 1 beats in-sample seasonal-naive. Replace `--season` with the real period (7 daily, 12 monthly, 52 weekly).
3. **Candidate models** only if baselines leave room: ETS or ARIMA (statsmodels), a regression with calendar features and lags, or gradient boosting on lag features. Add known drivers (price, promotions) only if they will be known at forecast time.
4. **Backtest the same way for every model**: rolling origin, several folds, forecasts at the real horizon, no peeking at future data in features or tuning. Report MAE (or MASE) per horizon step, not one number.
5. **Intervals**: give prediction intervals and check empirical coverage in the backtest; an 80% interval that covers 55% is miscalibrated.
6. **Deliver**: forecast with intervals, backtest table against baselines, assumptions (what would break it: promotions, outages, regime change), and a refresh cadence.

If history is shorter than two seasonal cycles, say seasonality cannot be estimated and use a simple level-and-trend model.
