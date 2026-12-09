"""DIAG-004, read-only. factory's dispatcher fires, split by whether the pass evaluated anything, in the windows the
fixes' readings used. A fire followed by `dispatch is <reason>; nothing evaluated` read no tree and could refuse no
task, so it cannot show a dirty-tree notice. Writes stdout only."""
import re
from collections import Counter
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
logs = sorted((FACTORY / "logs" / "dispatch").glob("seldon_dispatch.*.log")) + [FACTORY / "logs" / "seldon_dispatch.log"]
FIRE = re.compile(r"^=== (20\S+Z) \| seldon-dispatch fire")
NOTHING = re.compile(r"^dispatch is (\w+); nothing evaluated")
fires = []
for log in logs:
    cur = None
    with open(log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = FIRE.match(line)
            if m:
                cur = {"at": m.group(1), "why": None, "dirty": 0}
                fires.append(cur)
                continue
            if cur is None:
                continue
            n = NOTHING.match(line)
            if n:
                cur["why"] = n.group(1)
            if re.match(r"^\s+[0-9a-f?]{1,8} dirty_tree: ", line):
                cur["dirty"] += 1

WINDOWS = [
    ("48 h before factory's cut-over (FAC-321 reading, 'before')", "2026-12-04T18:12:58Z", "2026-12-06T18:12:58Z"),
    ("48 h after factory's cut-over (FAC-321 reading, 'after')", "2026-12-06T18:12:58Z", "2026-12-08T18:12:58Z"),
    ("SEL-149 merged to the operator's stop", "2026-12-05T20:21:00Z", "2026-12-06T18:27:00Z"),
    ("SEL-153 merged to the operator's stop", "2026-12-06T08:06:00Z", "2026-12-06T18:27:00Z"),
    ("stop lifted to this reading", "2026-12-08T23:00:00Z", "2026-12-09T23:59:59Z"),
]
for name, a, b in WINDOWS:
    w = [f for f in fires if a <= f["at"] < b]
    why = Counter(f["why"] or "evaluated" for f in w)
    dirty = sum(1 for f in w if f["dirty"])
    last = w[-1]["at"] if w else "-"
    print(f"{name}: {a} to {b}: fires {len(w)}; {dict(why)}; passes that refused a task dirty_tree {dirty}; last fire {last}")
first_stop = next((f["at"] for f in fires if f["at"] >= "2026-12-06T12:00:00Z" and f["why"] == "stop_file"), None)
last_stop = [f["at"] for f in fires if f["why"] == "stop_file"]
print(f"first stop_file fire on or after 2026-12-06T12:00Z: {first_stop}; last stop_file fire on record: {last_stop[-1] if last_stop else '-'}")
