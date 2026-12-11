#!/usr/bin/env python3
"""Split a change in a rate metric into 'rate' and 'mix' effects by segment (stdlib).
  python decompose.py data.csv --segment country --period week --num orders --den sessions [--base 2024-W01 --cmp 2024-W02]
Rows are (segment, period, num, den); repeated rows are summed. Exact: sum of effects == total change.   |   --selftest"""
import argparse, csv, sys
from collections import defaultdict


def decompose(table, p0, p1):
    """table[(seg, period)] = (num, den). Returns (R0, R1, rows) with rows = (seg, rate_effect, mix_effect)."""
    segs = sorted({s for s, _ in table})
    d0 = sum(table.get((s, p0), (0, 0))[1] for s in segs); d1 = sum(table.get((s, p1), (0, 0))[1] for s in segs)
    if d0 == 0 or d1 == 0: raise ValueError("a period has zero denominator")
    R0 = sum(table.get((s, p0), (0, 0))[0] for s in segs) / d0; R1 = sum(table.get((s, p1), (0, 0))[0] for s in segs) / d1
    Rm = (R0 + R1) / 2; rows = []
    for s in segs:
        n0, m0 = table.get((s, p0), (0, 0)); n1, m1 = table.get((s, p1), (0, 0)); w0, w1 = m0 / d0, m1 / d1
        r0 = n0 / m0 if m0 else None; r1 = n1 / m1 if m1 else None
        if r0 is None or r1 is None:        # segment appears/disappears: its whole contribution is mix
            rate = 0.0; mix = (n1 / d1 - n0 / d0) - Rm * (w1 - w0)
        else:
            rate = (w0 + w1) / 2 * (r1 - r0); mix = (w1 - w0) * ((r0 + r1) / 2 - Rm)
        rows.append((s, rate, mix))
    return R0, R1, rows


def load(path, seg, per, num, den):
    t = defaultdict(lambda: [0.0, 0.0])
    for r in csv.DictReader(open(path, newline="", encoding="utf-8-sig")):
        k = (r[seg], r[per]); t[k][0] += float(r[num]); t[k][1] += float(r[den])
    return {k: tuple(v) for k, v in t.items()}


def selftest():
    # Pure mix shift: each segment's rate is unchanged, but traffic moves to the low-rate segment.
    t = {("a", 0): (100, 1000), ("b", 0): (50, 100), ("a", 1): (200, 2000), ("b", 1): (50, 100)}
    R0, R1, rows = decompose(t, 0, 1)
    assert R1 < R0
    assert all(abs(r) < 1e-12 for _, r, _ in rows), rows               # no rate effect anywhere
    assert abs(sum(m for _, _, m in rows) - (R1 - R0)) < 1e-12
    # Pure rate change in one segment with constant mix
    t = {("a", 0): (100, 1000), ("b", 0): (50, 1000), ("a", 1): (100, 1000), ("b", 1): (80, 1000)}
    R0, R1, rows = decompose(t, 0, 1); d = {s: (r, m) for s, r, m in rows}
    assert abs(d["a"][0]) < 1e-12 and abs(d["b"][0] - 0.015) < 1e-12 and all(abs(m) < 1e-12 for _, m in d.values())
    # Exactness on a random-looking mixed case, including a segment that appears in period 1
    t = {("a", 0): (30, 300), ("b", 0): (10, 50), ("a", 1): (20, 150), ("b", 1): (12, 200), ("c", 1): (5, 10)}
    R0, R1, rows = decompose(t, 0, 1)
    assert abs(sum(r + m for _, r, m in rows) - (R1 - R0)) < 1e-12
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("file")
    for k in ("segment", "period", "num", "den"): ap.add_argument("--" + k, required=True)
    ap.add_argument("--base"); ap.add_argument("--cmp"); a = ap.parse_args()
    try:
        t = load(a.file, a.segment, a.period, a.num, a.den); periods = sorted({p for _, p in t})
        p0, p1 = (a.base, a.cmp) if a.base and a.cmp else (periods[-2], periods[-1]) if len(periods) >= 2 else sys.exit("error: need two periods")
        R0, R1, rows = decompose(t, p0, p1)
    except (ValueError, KeyError) as e: sys.exit(f"error: {e}")
    print(f"{a.num}/{a.den}: {p0} = {R0:.4%}  ->  {p1} = {R1:.4%}   change = {R1 - R0:+.4%}\n")
    print(f"{a.segment:20s} {'rate effect':>12s} {'mix effect':>12s} {'total':>12s}")
    for s, r, m in sorted(rows, key=lambda x: -abs(x[1] + x[2])): print(f"{s:20s} {r:+12.4%} {m:+12.4%} {r + m:+12.4%}")
    print(f"{'TOTAL':20s} {sum(r for _, r, _ in rows):+12.4%} {sum(m for _, _, m in rows):+12.4%} {R1 - R0:+12.4%}")
