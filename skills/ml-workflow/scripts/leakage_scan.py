#!/usr/bin/env python3
"""Quick leakage screen for tabular data (stdlib).
  python leakage_scan.py train.csv --target y [--test test.csv]   |   --selftest
Flags: features that (near-)perfectly track the target or alone reach AUC 0.85 on a binary target, target-like column names, rows shared by train and test."""
import argparse, csv, math, re, sys
from collections import defaultdict

NAMEY = re.compile(r"(target|label|outcome|result|churn|cancel|refund|convert|default|fraud|status|flag)", re.I)


def pearson(a, b):
    n = len(a); ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return 0.0 if sa == 0 or sb == 0 else sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def auc(x, y):
    """Rank AUC of x for binary y (1 = positive), ties averaged."""
    order = sorted(range(len(x)), key=lambda i: x[i]); ranks = [0.0] * len(x); i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and x[order[j + 1]] == x[order[i]]: j += 1
        for k in range(i, j + 1): ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    n1 = sum(y); n0 = len(y) - n1
    return None if n1 == 0 or n0 == 0 else (sum(r for r, v in zip(ranks, y) if v) - n1 * (n1 + 1) / 2) / (n1 * n0)


def scan(header, rows, target, test_rows=None):
    j = header.index(target); notes = []
    ty = []
    for r in rows:
        try: ty.append(float(r[j]))
        except ValueError: ty.append(None)
    binary = False
    numeric_target = all(v is not None for v in ty) and len(set(ty)) > 1
    binary = numeric_target and len(set(ty)) == 2
    for k, c in enumerate(header):
        if k == j: continue
        col = [r[k].strip() for r in rows]
        if NAMEY.search(c): notes.append(f"{c}: name looks outcome-related; confirm it is known at prediction time")
        if numeric_target:
            try:
                x = [float(v) for v in col]; r_ = pearson(x, ty)
                if abs(r_) > 0.95: notes.append(f"{c}: |corr with target| = {abs(r_):.3f}, almost certainly a leak or a proxy for the target")
                elif binary and (a_ := auc(x, [int(v == max(ty)) for v in ty])) is not None and max(a_, 1 - a_) >= 0.85:
                    notes.append(f"{c}: alone it separates the target with AUC {max(a_, 1 - a_):.3f}; treat as a leak until you confirm it is measured before prediction time (not at export or after the outcome window)")
                continue
            except ValueError: pass
            groups = defaultdict(set)
            for v, t in zip(col, ty): groups[v].add(t)
            multi = [g for g in groups.values()]
            pure = sum(len(rs) == 1 for rs in multi) == len(multi)
            if pure and len(groups) < len(rows) / 2 and len(groups) > 1:
                notes.append(f"{c}: every category maps to a single target value ({len(groups)} categories), check for leakage")
    if test_rows is not None:
        seen = {tuple(r) for r in rows}; dup = sum(tuple(r) in seen for r in test_rows)
        if dup: notes.append(f"{dup} test rows are exact copies of training rows (train/test overlap)")
    return notes


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f: d = list(csv.reader(f))
    return d[0], [r for r in d[1:] if len(r) == len(d[0])]


def selftest():
    h = ["a", "leaky", "status", "noise", "y"]
    rows = [[str(i % 7), str(2 * (i % 2) + 0.01 * (i % 3)), "x", str((i * 37) % 11), str(i % 2)] for i in range(60)]
    notes = scan(h, rows, "y", rows[:3])
    text = "\n".join(notes)
    assert "leaky" in text and "status" in text and "3 test rows" in text, text
    assert not any(n.startswith("noise") for n in notes), text
    h2 = ["gap", "weak", "y"]  # gap: strong but not >0.95 correlated; weak: ~chance
    rows2 = [[str(5 + (i * 7) % 11 + (60 if i % 4 == 0 else 0) + (50 if i % 40 == 3 else 0)), str((i * 13) % 17), str(int(i % 4 == 0))] for i in range(400)]
    text2 = "\n".join(scan(h2, rows2, "y"))
    assert "gap: alone it separates" in text2 and "weak" not in text2, text2
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("train"); ap.add_argument("--target", required=True); ap.add_argument("--test")
    a = ap.parse_args(); h, rows = read(a.train)
    if a.target not in h: sys.exit(f"error: no column {a.target!r}")
    tr = read(a.test)[1] if a.test else None
    out = scan(h, rows, a.target, tr)
    print("\n".join("⚑ " + n for n in out) if out else "no obvious leakage signals (this screen is shallow; still do the manual audit)")
