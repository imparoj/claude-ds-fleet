#!/usr/bin/env python3
"""Check every skill has valid frontmatter and run each script's self-test."""
import pathlib, re, subprocess, sys, json
root = pathlib.Path(__file__).resolve().parent.parent
bad = []
json.loads((root / ".claude-plugin/plugin.json").read_text())
json.loads((root / ".claude-plugin/marketplace.json").read_text())
skills = sorted(p.parent for p in root.glob("skills/*/SKILL.md"))
for d in skills:
    m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", (d / "SKILL.md").read_text())
    if not m: bad.append(f"{d.name}: bad frontmatter"); continue
    if m[1] != d.name: bad.append(f"{d.name}: name mismatch")
    if len(m[2]) < 100: bad.append(f"{d.name}: description too short to trigger well")
    for s in d.glob("scripts/*.py"):
        flag = ["selftest"] if s.name == "abtest.py" else ["--selftest"]
        r = subprocess.run([sys.executable, str(s), *flag], capture_output=True, text=True)
        if r.returncode or "ok" not in r.stdout: bad.append(f"{s.relative_to(root)}: selftest failed {r.stderr[-200:]}")
print(f"{len(skills)} skills checked")
if bad: sys.exit("\n".join(bad))
print("all ok")
