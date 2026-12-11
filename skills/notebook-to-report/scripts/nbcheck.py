#!/usr/bin/env python3
"""Reproducibility lint for .ipynb files (stdlib).  python nbcheck.py notebook.ipynb  |  --selftest"""
import json, re, sys

RULES = [
    (r"/(Users|home)/[^\s'\"]+|[A-Za-z]:\\\\", "absolute path (parameterize or use a relative path)"),
    (r"np\.random\.(rand|randn|randint|choice|shuffle|normal|permutation)\b", "global numpy RNG without a seed (use np.random.default_rng(seed))"),
    (r"^\s*!pip install|^\s*%pip install", "inline pip install (pin versions in requirements instead)"),
    (r"\.sample\((?![^)]*random_state)", "DataFrame.sample without random_state"),
    (r"train_test_split\((?![^)]*random_state)", "train_test_split without random_state"),
    (r"(KFold|StratifiedKFold)\([^)]*shuffle\s*=\s*True(?![^)]*random_state)", "shuffled KFold without random_state"),
]


def check(nb):
    cells = [c for c in nb.get("cells", []) if c.get("cell_type") == "code"]; out = []
    counts = [c.get("execution_count") for c in cells]
    ran = [n for n in counts if n is not None]
    if None in counts and ran: out.append(f"{counts.count(None)} code cells never executed (stale or dead code?)")
    if ran != sorted(ran): out.append("cells were executed out of order; results may not reproduce on Run All")
    for i, c in enumerate(cells):
        src = "".join(c.get("source", []))
        for rx, msg in RULES:
            if re.search(rx, src, re.M): out.append(f"cell {i}: {msg}")
        if any(o.get("output_type") == "error" for o in c.get("outputs", [])): out.append(f"cell {i}: saved output contains an error")
    seeded = any(re.search(r"seed\(|default_rng\(|random_state", "".join(c.get("source", []))) for c in cells)
    uses_rand = any(re.search(r"random|sample\(|shuffle", "".join(c.get("source", []))) for c in cells)
    if uses_rand and not seeded: out.append("randomness used but no seed found anywhere")
    return out


def selftest():
    code = lambda s, n: {"cell_type": "code", "source": [s], "execution_count": n, "outputs": []}
    bad = {"cells": [code("import numpy as np\nx = np.random.rand(3)", 3), code("df = pd.read_csv('/Users/me/data.csv')", 1),
                     code("train_test_split(X, y)", None), {"cell_type": "markdown", "source": ["hi"]}]}
    msgs = "\n".join(check(bad))
    for must in ("absolute path", "global numpy RNG", "train_test_split without random_state", "out of order", "never executed", "no seed"): assert must in msgs, (must, msgs)
    good = {"cells": [code("rng = np.random.default_rng(0)\nx = rng.random(3)", 1), code("df = pd.read_csv(PATH)", 2)]}
    assert check(good) == [], check(good)
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    if len(sys.argv) != 2: sys.exit(__doc__)
    try: nb = json.load(open(sys.argv[1], encoding="utf-8"))
    except (OSError, ValueError) as e: sys.exit(f"error: {e}")
    out = check(nb); print("\n".join("⚑ " + m for m in out) if out else "no reproducibility issues found")
    sys.exit(1 if out else 0)
