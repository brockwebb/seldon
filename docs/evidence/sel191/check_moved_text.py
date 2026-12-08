"""SEL-191: check that every live line classed skill, keep or duplicate is present, verbatim, where classification.csv
says it went. Prints each line that is not found verbatim, so every edit is visible. Run from the repo root:
python3 docs/evidence/sel191/check_moved_text.py
"""
import csv
import pathlib
import re

HERE = pathlib.Path(__file__).parent
LIVE = pathlib.Path.home() / "GitHub" / "CLAUDE.md"
lines = LIVE.read_text(encoding="utf-8").splitlines()
proposed = (HERE / "CLAUDE.proposed.md").read_text(encoding="utf-8")
skills = {p.parent.name: p.read_text(encoding="utf-8") for p in (HERE / "skills").glob("*/SKILL.md")}
skills["fixing-a-fault-live"] = (pathlib.Path.home() / "GitHub/claude-skills/skills/fixing-a-fault/SKILL.md").read_text()

not_verbatim = 0
for row in csv.DictReader((HERE / "classification.csv").open(encoding="utf-8")):
    s, e = map(int, row["line_range"].split("-"))
    cls, dest = row["class"], row["destination"]
    if cls == "keep":
        targets = {"CLAUDE.proposed.md": proposed}
    elif cls == "skill":
        targets = {k: v for k, v in skills.items() if k in dest}
    else:
        continue
    if not targets:
        print(f"NO TARGET for {row['line_range']} {dest}")
        not_verbatim += 1
        continue
    for n in range(s, e + 1):
        text = lines[n - 1].strip()
        if not text or text == "---" or re.fullmatch(r"#+ .*", text) and cls == "skill":
            continue
        if not any(text in body for body in targets.values()):
            not_verbatim += 1
            print(f"line {n} [{cls} -> {', '.join(targets)}] not verbatim: {text[:110]}")
print(f"lines not verbatim at destination: {not_verbatim}")
