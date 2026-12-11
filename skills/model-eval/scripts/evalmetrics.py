#!/usr/bin/env python3
"""Binary-classifier evaluation from a CSV of labels and scores (stdlib).
  python evalmetrics.py preds.csv --y y --score p [--cost-fp 1 --cost-fn 5] [--boot 500]   |   --selftest"""
import argparse, csv, math, random, sys


def auc(y, s):
    """Rank-based ROC AUC with average ranks for ties."""
    pairs = sorted(zip(s, y)); n = len(pairs); ranks = [0.0] * n; i = 0
    while i < n:
        j = i
        while j + 1 < n and pairs[j + 1][0] == pairs[i][0]: j += 1
        for k in range(i, j + 1): ranks[k] = (i + j) / 2 + 1
        i = j + 1
    pos = sum(y); neg = n - pos
    if pos == 0 or neg == 0: raise ValueError("need both classes")
    return (sum(r for r, (_, yy) in zip(ranks, pairs) if yy) - pos * (pos + 1) / 2) / (pos * neg)


def avg_precision(y, s):
    """Average precision, step-wise over distinct thresholds (same definition as scikit-learn)."""
    order = sorted(set(s), reverse=True); pos = sum(y); tp = fp = 0; prev_r = 0.0; ap = 0.0
    for t in order:
        for yy, ss in zip(y, s):
            if ss == t: tp += yy; fp += 1 - yy
        r = tp / pos; p = tp / (tp + fp); ap += (r - prev_r) * p; prev_r = r
    return ap


def brier(y, s): return sum((a - b) ** 2 for a, b in zip(y, s)) / len(y)


def logloss(y, s, eps=1e-15):
    return -sum(math.log(min(max(p, eps), 1 - eps)) if a else math.log(1 - min(max(p, eps), 1 - eps)) for a, p in zip(y, s)) / len(y)


def ece(y, s, bins=10):
    """Expected calibration error, equal-count bins; tied scores always share a bin."""
    pairs = sorted(zip(s, y)); n = len(pairs); groups = {}; first = 0
    for i, (p, a) in enumerate(pairs):
        if i and p != pairs[i - 1][0]: first = i
        groups.setdefault(min(bins - 1, first * bins // n), []).append((p, a))
    return sum(len(c) / n * abs(sum(p for p, _ in c) / len(c) - sum(a for _, a in c) / len(c)) for c in groups.values())


def boot_ci(fn, y, s, B=500, seed=0, alpha=0.05):
    rng = random.Random(seed); n = len(y); vals = []
    for _ in range(B):
        idx = [rng.randrange(n) for _ in range(n)]; yy = [y[i] for i in idx]; ss = [s[i] for i in idx]
        try: vals.append(fn(yy, ss))
        except ValueError: pass
    vals.sort(); return vals[int(alpha / 2 * len(vals))], vals[int((1 - alpha / 2) * len(vals)) - 1]


def threshold_table(y, s, cost_fp=1.0, cost_fn=1.0, steps=10):
    pos = sum(y); rows = []
    for t in sorted({quantile for quantile in (sorted(s)[min(len(s) - 1, int(len(s) * k / steps))] for k in range(1, steps))}):
        tp = sum(1 for a, p in zip(y, s) if p >= t and a); fp = sum(1 for a, p in zip(y, s) if p >= t and not a)
        fn = pos - tp; flagged = tp + fp
        rows.append(dict(t=t, precision=tp / flagged if flagged else float("nan"), recall=tp / pos, flagged=flagged / len(y), cost=cost_fp * fp + cost_fn * fn))
    return rows


def selftest():
    g = random.Random(0); y = []; s = []
    for _ in range(400):
        yi = 1 if g.random() < 0.3 else 0
        s.append(round(min(1, max(0, g.gauss(0.65 if yi else 0.35, 0.2))), 3)); y.append(yi)
    # reference values from scikit-learn 1.10 on exactly this data
    assert abs(auc(y, s) - 0.8493303571428572) < 1e-12
    assert abs(avg_precision(y, s) - 0.7168031153377195) < 1e-12
    assert abs(brier(y, s) - 0.16650579499999998) < 1e-12
    assert abs(logloss(y, s) - 0.4988203001630512) < 1e-12
    base = sum(y) / len(y); assert ece(y, [base] * len(y)) < 1e-12      # constant base-rate score is calibrated
    assert ece(y, [0.99 if a == 0 else 0.01 for a in y]) > 0.9         # confidently wrong
    lo, hi = boot_ci(auc, y, s, B=200); assert lo < 0.8493 < hi
    try: auc([1, 1], [0.1, 0.2]); raise SystemExit("expected ValueError")
    except ValueError: pass
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--y", default="y"); ap.add_argument("--score", default="score")
    ap.add_argument("--cost-fp", type=float, default=1.0); ap.add_argument("--cost-fn", type=float, default=1.0); ap.add_argument("--boot", type=int, default=500)
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(a.file, newline="", encoding="utf-8-sig"))]
    try:
        y = [int(float(r[a.y])) for r in rows]; s = [float(r[a.score]) for r in rows]
        if not set(y) <= {0, 1}: raise ValueError("labels must be 0/1")
        if not all(0 <= v <= 1 for v in s): raise ValueError("scores must be probabilities in [0,1]; apply a sigmoid first")
        print(f"n={len(y)} prevalence={sum(y) / len(y):.3f}")
        for name, fn in (("ROC AUC", auc), ("Avg precision", avg_precision), ("Brier", brier)):
            lo, hi = boot_ci(fn, y, s, a.boot); print(f"{name:14s} {fn(y, s):.4f}  95% CI [{lo:.4f}, {hi:.4f}]")
        print(f"{'Log loss':14s} {logloss(y, s):.4f}\n{'ECE (10 bins)':14s} {ece(y, s):.4f}\n\nthreshold  precision  recall  flagged  cost(fp={a.cost_fp:g}, fn={a.cost_fn:g})")
        for r in threshold_table(y, s, a.cost_fp, a.cost_fn): print(f"{r['t']:9.3f}  {r['precision']:9.3f}  {r['recall']:6.3f}  {r['flagged']:7.1%}  {r['cost']:g}")
    except (ValueError, KeyError) as e: sys.exit(f"error: {e}")
