#!/usr/bin/env python3
"""Stdlib CSV profiler.  python profile.py file.csv  |  python profile.py --selftest"""
import csv, re, sys
from collections import Counter, defaultdict

MISSING = {"", "na", "n/a", "null", "none", "nan"}
TEXT_SENTINELS = {"-", "unknown", "?", "tbd", "n.a."}
NUM_SENTINELS = {-1.0, -999.0, 9999.0, 99999.0}
DATE_FORMATS = [(r"\d{4}-\d{2}-\d{2}", "YYYY-MM-DD"), (r"\d{2}/\d{2}/\d{4}", "DD/MM/YYYY or MM/DD/YYYY"),
                (r"\d{4}/\d{2}/\d{2}", "YYYY/MM/DD"), (r"\d{1,2}-[A-Za-z]{3}-\d{2,4}", "D-Mon-YY")]


def num(s):
    try: return float(s)
    except ValueError: return None


def profile(rows, header):
    """rows: list of lists (ragged rows are reported, not crashed on). Returns (columns, dup_rows, ragged)."""
    width = len(header)
    ragged = [i + 2 for i, r in enumerate(rows) if len(r) != width]
    rows = [r + [""] * (width - len(r)) if len(r) < width else r[:width] for r in rows]
    n = len(rows); out = []
    for j, c in enumerate(header):
        vals = [r[j].strip() for r in rows]
        miss = sum(v.lower() in MISSING for v in vals)
        present = [v for v in vals if v.lower() not in MISSING]
        nums = [x for x in map(num, present) if x is not None]
        numeric = bool(present) and len(nums) >= 0.9 * len(present)
        distinct = len(set(vals)); flags = []
        if n and miss / n > 0.2: flags.append(f"{miss / n:.0%} missing")
        if distinct == 1: flags.append("constant")
        if n > 20 and distinct == n: flags.append("all values unique (id?)")
        if numeric:
            bad = len(present) - len(nums)
            if bad: flags.append(f"{bad} non-numeric values in numeric column")
            hits = Counter(x for x in nums if x in NUM_SENTINELS)
            if hits: flags.append("possible sentinels kept in stats: " + ", ".join(f"{k:g}×{v}" for k, v in hits.items()))
            if len(nums) > 4:
                s = sorted(nums); q1, q3 = s[len(s) // 4], s[3 * len(s) // 4]; iqr = q3 - q1
                k = sum(x < q1 - 3 * iqr or x > q3 + 3 * iqr for x in nums) if iqr else 0
                if k: flags.append(f"{k} extreme outliers (3*IQR)")
        else:
            ts = [v for v in present if v.lower() in TEXT_SENTINELS]
            if ts: flags.append(f"{len(ts)} sentinel-like text values ({', '.join(sorted(set(ts)))})")
            fmts = Counter(label for v in present for rx, label in DATE_FORMATS if re.fullmatch(rx, v))
            if sum(fmts.values()) >= 0.8 * len(present) and present:
                flags.append("date column" + (f" with MIXED formats {dict(fmts)}" if len(fmts) > 1 else f" ({next(iter(fmts))})"))
            groups = defaultdict(set)
            for v in present: groups[re.sub(r"\s+", " ", v.lower())].add(v)
            variants = [sorted(g) for g in groups.values() if len(g) > 1]
            if variants and distinct < max(50, n // 2): flags.append(f"{len(variants)} categories differ only by case/whitespace, e.g. {variants[0][:3]}")
        rng = f"{min(nums):g}..{max(nums):g}" if numeric and nums else ""
        out.append(dict(col=c, type="numeric" if numeric else "text", missing=miss, distinct=distinct, range=rng, flags=flags))
    dups = sum(v - 1 for v in Counter(tuple(r) for r in rows).values() if v > 1)
    return out, dups, ragged


def render(rep, dups, ragged, n):
    lines = [f"{n} rows, {len(rep)} columns, {dups} duplicate rows"]
    if ragged: lines.append(f"⚑ {len(ragged)} rows have the wrong number of fields (file lines {ragged[:5]}{'…' if len(ragged) > 5 else ''}); padded/truncated for profiling")
    lines.append("")
    for r in rep:
        lines.append(f"- {r['col']} [{r['type']}] missing={r['missing']} distinct={r['distinct']} {r['range']}".rstrip() + (f"  ⚑ {'; '.join(r['flags'])}" if r["flags"] else ""))
    return "\n".join(lines)


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        data = list(csv.reader(f))
    if len(data) < 2: sys.exit("error: need a header and at least one row")
    return data[0], data[1:]


def selftest():
    import io
    body = "\n".join(f"{i},{i},a,2024-01-{i % 28 + 1:02d},{'Yes' if i % 2 else 'yes '}" for i in range(30))
    data = "id,amt,cat,day,flag\n" + body + "\n5,5,a,2024-01-06,Yes\n31,9999,a,01/02/2024,yes\n32,,a,2024-01-03,Yes\n33,3,b,2024-01-03,Yes,EXTRA\n"
    rows = list(csv.reader(io.StringIO(data))); rep, dups, ragged = profile(rows[1:], rows[0])
    by = {r["col"]: r for r in rep}
    assert ragged == [35], ragged                                  # ragged row reported, no crash
    assert dups == 1, dups
    assert "constant" not in by["amt"]["flags"] and by["amt"]["range"].endswith("9999")   # sentinel stays in stats
    assert any("9999" in f for f in by["amt"]["flags"]) and by["amt"]["missing"] == 1
    assert any("MIXED" in f for f in by["day"]["flags"]), by["day"]
    assert any("case/whitespace" in f for f in by["flag"]["flags"]), by["flag"]
    ids = [str(i) for i in range(40)]; r2, _, _ = profile([[i] for i in ids], ["uid"])
    assert any("unique" in f for f in r2[0]["flags"]), r2     # numeric ids are caught too
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest()
    elif len(sys.argv) == 2:
        h, rows = read(sys.argv[1]); rep, dups, ragged = profile(rows, h); print(render(rep, dups, ragged, len(rows)))
    else: sys.exit(__doc__)
