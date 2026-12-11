#!/usr/bin/env python3
"""Rolling-origin backtest of naive vs seasonal-naive. python backtest.py file.csv --value y --season 7 --horizon 14 | --selftest"""
import argparse, csv, sys

def mae(a, f): return sum(abs(x - y) for x, y in zip(a, f)) / len(a)

def naive(train, h, m): return [train[-1]] * h
def snaive(train, h, m): return [train[len(train) - m + (i % m)] for i in range(h)]

def backtest(y, season, horizon, folds=5):
    """Return {model: mean MAE} over rolling origins; first fold needs 2 full seasons of training."""
    start = max(2 * season, len(y) - folds * horizon)
    res = {"naive": [], "snaive": []}
    t = start
    while t + horizon <= len(y):
        train, test = y[:t], y[t:t + horizon]
        res["naive"].append(mae(test, naive(train, horizon, season)))
        res["snaive"].append(mae(test, snaive(train, horizon, season)))
        t += horizon
    if not res["naive"]: raise ValueError("series too short for this season/horizon")
    return {k: sum(v) / len(v) for k, v in res.items()}, len(res["naive"])

def selftest():
    y = [10 + (i % 7) * 2 for i in range(70)]  # perfectly seasonal
    r, n = backtest(y, 7, 7)
    assert r["snaive"] == 0 and r["naive"] > 0 and n >= 1, (r, n)
    try: backtest(y[:10], 7, 7); raise SystemExit("expected ValueError")
    except ValueError: pass
    print("ok")

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--value", required=True)
    ap.add_argument("--season", type=int, required=True); ap.add_argument("--horizon", type=int, required=True)
    a = ap.parse_args()
    y = [float(r[a.value]) for r in csv.DictReader(open(a.file, newline="", encoding="utf-8-sig")) if r[a.value].strip()]
    r, n = backtest(y, a.season, a.horizon)
    print(f"{n} folds, horizon {a.horizon}, season {a.season}")
    for k, v in r.items(): print(f"{k:8s} MAE {v:.4g}  MAE relative to naive {v / r['naive']:.3f}" if r["naive"] else f"{k} MAE {v:.4g}")
