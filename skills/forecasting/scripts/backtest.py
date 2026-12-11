#!/usr/bin/env python3
"""Rolling-origin backtest of naive vs seasonal-naive, with MASE and interval coverage.
  python backtest.py file.csv --value y --season 7 --horizon 14 [--date day]   |   --selftest"""
import argparse, csv, sys
from datetime import date, timedelta


def mae(a, f): return sum(abs(x - y) for x, y in zip(a, f)) / len(a)
def naive(train, h, m): return [train[-1]] * h
def snaive(train, h, m): return [train[len(train) - m + (i % m)] for i in range(h)]


def quantile(xs, q):
    s = sorted(xs); k = (len(s) - 1) * q; lo = int(k); hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def backtest(y, season, horizon, folds=5, level=0.8):
    """Rolling origins; each fold trains on y[:t]. Returns metrics dict and number of folds."""
    if season < 1 or horizon < 1: raise ValueError("season and horizon must be >= 1")
    start = max(2 * season, len(y) - folds * horizon)
    errs = {"naive": [], "snaive": []}; scaled = []; hit = tot = 0; t = start
    while t + horizon <= len(y):
        train, test = y[:t], y[t:t + horizon]
        errs["naive"].append(mae(test, naive(train, horizon, season)))
        sf = snaive(train, horizon, season); errs["snaive"].append(mae(test, sf))
        scale = mae(train[season:], train[:-season])           # in-sample seasonal-naive MAE: the MASE denominator
        scaled.append(errs["snaive"][-1] / scale if scale else float("nan"))
        resid = [a - b for a, b in zip(train[season:], train[:-season])]
        lo, hi = quantile(resid, (1 - level) / 2), quantile(resid, 1 - (1 - level) / 2)
        hit += sum(f + lo <= a <= f + hi for a, f in zip(test, sf)); tot += horizon
        t += horizon
    if not errs["naive"]: raise ValueError("series too short for this season/horizon (need 2 seasons + 1 horizon)")
    k = len(errs["naive"])
    return dict(naive_mae=sum(errs["naive"]) / k, snaive_mae=sum(errs["snaive"]) / k,
                snaive_mase=sum(scaled) / k, snaive_coverage=hit / tot, level=level), k


def load(path, value, date_col=None):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8-sig")))
    if value not in (rows[0] if rows else {}): raise ValueError(f"column {value!r} not found")
    blanks = [i + 2 for i, r in enumerate(rows) if not r[value].strip()]
    if blanks: raise ValueError(f"{len(blanks)} blank values (file lines {blanks[:5]}); fill or interpolate them first, "
                                "dropping them would shift the seasonal lag")
    if date_col:
        ds = [date.fromisoformat(r[date_col].strip()[:10]) for r in rows]
        if ds != sorted(ds): raise ValueError("rows are not in date order")
        gaps = [(a, b) for a, b in zip(ds, ds[1:]) if (b - a) != min(b - a for a, b in zip(ds, ds[1:]))]
        if gaps: raise ValueError(f"irregular spacing: {len(gaps)} gaps, first {gaps[0][0]} -> {gaps[0][1]}; reindex to a regular grid")
    return [float(r[value]) for r in rows]


def selftest():
    y = [10 + (i % 7) * 2 for i in range(70)]
    r, n = backtest(y, 7, 7)
    assert r["snaive_mae"] == 0 and r["naive_mae"] > 0 and n >= 1, (r, n)
    # noisy seasonal series: MASE ~1 and interval coverage near nominal 80%
    import random; g = random.Random(0)
    z = [10 + (i % 7) * 2 + g.gauss(0, 1) for i in range(400)]
    r, n = backtest(z, 7, 14, folds=20)
    assert 0.6 < r["snaive_mase"] < 1.4 and 0.65 < r["snaive_coverage"] < 0.95, r
    try: backtest(y[:10], 7, 7); raise SystemExit("expected ValueError")
    except ValueError: pass
    import os, tempfile
    d = tempfile.mkdtemp(); p = os.path.join(d, "g.csv")
    open(p, "w").write("day,y\n" + "\n".join(f"2024-01-{i + 1:02d},{'' if i == 5 else i}" for i in range(10)))
    try: load(p, "y", "day"); raise SystemExit("blank not caught")
    except ValueError as e: assert "blank" in str(e)
    open(p, "w").write("day,y\n2024-01-01,1\n2024-01-02,2\n2024-01-04,3\n2024-01-05,4")
    try: load(p, "y", "day"); raise SystemExit("gap not caught")
    except ValueError as e: assert "irregular" in str(e)
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--value", required=True)
    ap.add_argument("--season", type=int, required=True); ap.add_argument("--horizon", type=int, required=True)
    ap.add_argument("--date"); ap.add_argument("--folds", type=int, default=5)
    a = ap.parse_args()
    try:
        r, k = backtest(load(a.file, a.value, a.date), a.season, a.horizon, a.folds)
    except (ValueError, KeyError) as e: sys.exit(f"error: {e}")
    print(f"{k} folds, horizon {a.horizon}, season {a.season}")
    print(f"naive    MAE {r['naive_mae']:.4g}")
    print(f"snaive   MAE {r['snaive_mae']:.4g}  (relative to naive {r['snaive_mae'] / r['naive_mae']:.3f}, MASE {r['snaive_mase']:.3f})")
    print(f"snaive {r['level']:.0%} empirical interval coverage: {r['snaive_coverage']:.0%}")
