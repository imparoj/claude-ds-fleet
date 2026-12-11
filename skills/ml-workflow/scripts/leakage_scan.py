#!/usr/bin/env python3
"""Quick leakage screen for tabular data (stdlib).
  python leakage_scan.py train.csv --target y [--test test.csv]   |   --selftest
Flags: features that (near-)perfectly track the target, target-like column names, rows shared by train and test."""
import argparse, csv, math, re, sys
from collections import defaultdict

NAMEY = re.compile(r"(target|label|outcome|result|churn|cancel|refund|convert|default|fraud|status|flag)", re.I)


def pearson(a, b):
    n = len(a); ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return 0.0 if sa == 0 or sb == 0 else sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def scan(header, rows, target, test_rows=None):
    j = header.index(target); notes = []
    ty = []
    for r in rows:
        try: ty.append(float(r[j]))
        except ValueError: ty.append(None)
    numeric_target = all(v is not None for v in ty) and len(set(ty)) > 1
    for k, c in enumerate(header):
        if k == j: continue
        col = [r[k].strip() for r in rows]
        if NAMEY.search(c): notes.append(f"{c}: name looks outcome-related; confirm it is known at prediction time")
        if numeric_target:
            try:
                x = [float(v) for v in col]; r_ = pearson(x, ty)
                if abs(r_) > 0.95: notes.append(f"{c}: |corr with target| = {abs(r_):.3f}, almost certainly a leak or a proxy for the target")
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
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("train"); ap.add_argument("--target", required=True); ap.add_argument("--test")
    a = ap.parse_args(); h, rows = read(a.train)
    if a.target not in h: sys.exit(f"error: no column {a.target!r}")
    tr = read(a.test)[1] if a.test else None
    out = scan(h, rows, a.target, tr)
    print("\n".join("⚑ " + n for n in out) if out else "no obvious leakage signals (this screen is shallow; still do the manual audit)")
