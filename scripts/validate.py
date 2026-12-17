#!/usr/bin/env python3
"""Repo checks: manifests parse, skill frontmatter, README lists every skill, links to bundled files resolve,
every script passes its self-test.  Add --recipes to also run reference recipes (needs numpy, pandas, scipy, statsmodels, scikit-learn)."""
import json, pathlib, re, subprocess, sys

root = pathlib.Path(__file__).resolve().parent.parent
bad = []
plugin = json.loads((root / ".claude-plugin/plugin.json").read_text())
market = json.loads((root / ".claude-plugin/marketplace.json").read_text())
skills = sorted(p.parent for p in root.glob("skills/*/SKILL.md"))
readme = (root / "README.md").read_text()
word = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve", 13: "Thirteen", 14: "Fourteen"}.get(len(skills), str(len(skills)))
for label, text in (("plugin.json", plugin["description"]), ("marketplace.json", market["plugins"][0]["description"]), ("README", readme)):
    m = re.search(r"\b(One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Eleven|Twelve|Thirteen|Fourteen)\b (?:data science )?skills", text)
    if m and m[1] != word: bad.append(f"{label}: says {m[1]} skills but there are {len(skills)}")
if f"skills-{len(skills)}-" not in readme: bad.append("README badge does not show the current skill count")

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True); return r.returncode == 0 and "ok" in r.stdout + r.stderr, r.stdout + r.stderr

for d in skills:
    text = (d / "SKILL.md").read_text()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m: bad.append(f"{d.name}: no frontmatter"); continue
    fm = dict(re.findall(r"^([a-z-]+): (.+)$", m[1], re.M))
    if fm.get("name") != d.name: bad.append(f"{d.name}: name field {fm.get('name')!r} != folder")
    if len(fm.get("description", "")) < 100: bad.append(f"{d.name}: description too short to trigger well")
    if len(text.splitlines()) > 500: bad.append(f"{d.name}: SKILL.md over 500 lines")
    if d.name not in readme: bad.append(f"{d.name}: not mentioned in README")
    for ref in set(re.findall(r"`((?:scripts|references)/[\w./-]+)`", text)):
        if not (d / ref).exists(): bad.append(f"{d.name}: SKILL.md points to missing {ref}")
    for s in d.glob("scripts/*.py"):
        ok, out = run([sys.executable, str(s), "--selftest"])
        if not ok: bad.append(f"{s.relative_to(root)}: selftest failed: {out[-300:]}")
    for case in (root / "evals" / d.name).glob("*/"):
        for need in ("prompt.md", "case.yaml"):
            if not (case / need).exists(): bad.append(f"{case.relative_to(root)}: missing {need}")
        if not list(case.glob("graders/*.md")): bad.append(f"{case.relative_to(root)}: no graders")
ok, out = run([sys.executable, str(root / "hooks/route.py"), "--selftest"])
if not ok: bad.append(f"hooks/route.py: selftest failed: {out[-300:]}")
if "--recipes" in sys.argv:
    for r in root.glob("skills/*/references/*.py"):
        ok, out = run([sys.executable, str(r)])
        if not ok and "Traceback" in out: bad.append(f"{r.relative_to(root)}: failed: {out[-300:]}")
print(f"{len(skills)} skills checked")
if bad: sys.exit("\n".join(bad))
print("all ok")
