#!/usr/bin/env python3
"""Stdlib CSV profiler: python profile.py file.csv  |  python profile.py --selftest"""
import csv, sys, io
from collections import Counter

SENTINELS = {"", "na", "n/a", "null", "none", "nan", "-", "unknown", "-1", "9999"}

def num(s):
    try: return float(s)
    except ValueError: return None

def profile(rows):
    """rows: list of dicts. Returns (report list, duplicate_row_count)."""
    cols = list(rows[0]) if rows else []
    out = []
    for c in cols:
        vals = [(r.get(c) or "").strip() for r in rows]
        n = len(vals)
        miss = sum(v.lower() in {"", "na", "n/a", "null", "none", "nan"} for v in vals)
        sent = sum(v.lower() in SENTINELS for v in vals) - miss
        present = [v for v in vals if v.lower() not in SENTINELS]
        nums = [x for x in map(num, present) if x is not None]
        numeric = bool(present) and len(nums) >= 0.9 * len(present)
        distinct = len(set(vals))
        flags = []
        if miss / n > 0.2: flags.append(f"{miss/n:.0%} missing")
        if distinct == 1: flags.append("constant")
        if sent: flags.append(f"{sent} sentinel-like values")
        if not numeric and distinct > 0.9 * n and n > 20: flags.append("near-unique text (id?)")
        if 0 < len(nums) < len(present) and numeric: flags.append(f"{len(present)-len(nums)} non-numeric in numeric column")
        if numeric and len(nums) > 4:
            s = sorted(nums); q1, q3 = s[len(s)//4], s[3*len(s)//4]; iqr = q3 - q1
            out_n = sum(x < q1 - 3*iqr or x > q3 + 3*iqr for x in nums) if iqr else 0
            if out_n: flags.append(f"{out_n} extreme outliers (3*IQR)")
        rng = f"{min(nums):g}..{max(nums):g}" if numeric and nums else ""
        out.append(dict(col=c, type="numeric" if numeric else "text", missing=miss, distinct=distinct, range=rng, flags=flags))
    dups = sum(v - 1 for v in Counter(tuple(r.values()) for r in rows).values() if v > 1)
    return out, dups

def render(rep, dups, n):
    lines = [f"{n} rows, {len(rep)} columns, {dups} duplicate rows", ""]
    for r in rep:
        lines.append(f"- {r['col']} [{r['type']}] missing={r['missing']} distinct={r['distinct']} {r['range']}" + (f"  ⚑ {'; '.join(r['flags'])}" if r["flags"] else ""))
    return "\n".join(lines)

def selftest():
    data = "id,amt,cat\n" + "\n".join(f"{i},{i},a" for i in range(30)) + "\n5,5,a\n31,9999,a\n32,,a\n"
    rows = list(csv.DictReader(io.StringIO(data)))
    rep, dups = profile(rows)
    by = {r["col"]: r for r in rep}
    assert dups == 1, dups
    assert "constant" in by["cat"]["flags"]
    assert by["amt"]["missing"] == 1 and any("sentinel" in f for f in by["amt"]["flags"])
    print("ok")

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest()
    elif len(sys.argv) == 2:
        rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8-sig")))
        if not rows: sys.exit("empty file")
        rep, dups = profile(rows); print(render(rep, dups, len(rows)))
    else: sys.exit(__doc__)
