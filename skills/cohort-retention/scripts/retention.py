#!/usr/bin/env python3
"""Cohort retention table and Kaplan-Meier survival (stdlib).
  python retention.py cohort events.csv --user user_id --date ts [--period week|month|day] [--max 8]
  python retention.py km durations.csv --time days --event churned
  python retention.py --selftest"""
import argparse, csv, sys
from collections import defaultdict
from datetime import date


def pidx(d, period):
    return d.toordinal() if period == "day" else d.toordinal() // 7 if period == "week" else d.year * 12 + d.month


def cohort_table(events, period="week", maxp=8):
    """events: iterable of (user, date). Cohort = period of first activity. Returns {cohort: [size, r1, r2, ...]} (fractions)."""
    first = {}; active = defaultdict(set)
    for u, d in events:
        p = pidx(d, period); first[u] = min(first.get(u, p), p); active[u].add(p)
    size = defaultdict(int); hits = defaultdict(lambda: defaultdict(int))
    for u, c in first.items():
        size[c] += 1
        for p in active[u]:
            if 0 <= p - c <= maxp: hits[c][p - c] += 1
    return {c: [size[c]] + [hits[c][k] / size[c] for k in range(maxp + 1)] for c in sorted(size)}


def kaplan_meier(times, events):
    """Returns [(t, S(t))] at each distinct event time. events: 1 = event observed, 0 = censored."""
    data = sorted(zip(times, events)); n = len(data); s = 1.0; out = []; i = 0
    while i < len(data):
        t = data[i][0]; d = c = 0
        while i < len(data) and data[i][0] == t: d += data[i][1]; c += 1 - data[i][1]; i += 1
        if d: s *= 1 - d / n; out.append((t, s))
        n -= d + c
    return out


def selftest():
    # reference: statsmodels SurvfuncRight on this data
    T = [3, 5, 5, 8, 10, 12, 12, 15, 20, 22]; E = [1, 1, 0, 1, 1, 1, 0, 1, 0, 1]
    ref = [(3, 0.9), (5, 0.8), (8, 0.685714), (10, 0.571429), (12, 0.457143), (15, 0.304762), (22, 0.0)]
    got = kaplan_meier(T, E); assert len(got) == len(ref)
    assert all(a[0] == b[0] and abs(a[1] - b[1]) < 1e-6 for a, b in zip(got, ref)), got
    ev = [("u1", date(2024, 1, 1)), ("u1", date(2024, 1, 9)), ("u2", date(2024, 1, 2)), ("u3", date(2024, 1, 10)), ("u3", date(2024, 1, 18))]
    t = cohort_table(ev, "week", 2); pass
    assert t[min(t)][1] == 1.0, t                 # week-0 retention is always 100%
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cohort"); c.add_argument("file"); c.add_argument("--user", required=True); c.add_argument("--date", required=True)
    c.add_argument("--period", choices=["day", "week", "month"], default="week"); c.add_argument("--max", type=int, default=8)
    k = sub.add_parser("km"); k.add_argument("file"); k.add_argument("--time", required=True); k.add_argument("--event", required=True)
    a = ap.parse_args()
    try:
        rows = list(csv.DictReader(open(a.file, newline="", encoding="utf-8-sig")))
        if a.cmd == "cohort":
            ev = [(r[a.user], date.fromisoformat(r[a.date].strip()[:10])) for r in rows]
            t = cohort_table(ev, a.period, a.max)
            print(f"{'cohort':>8s} {'size':>6s} " + " ".join(f"{a.period[0]}{i:<4d}" for i in range(a.max + 1)))
            for ci, (cp, v) in enumerate(t.items()): print(f"{ci:>8d} {v[0]:6d} " + " ".join(f"{x:5.0%}" for x in v[1:]))
            print("\nlater cohorts have fewer observable periods; don't read their empty tail as churn")
        else:
            for tt, s in kaplan_meier([float(r[a.time]) for r in rows], [int(float(r[a.event])) for r in rows]): print(f"t={tt:g}  S={s:.4f}")
    except (ValueError, KeyError) as e: sys.exit(f"error: {e}")
