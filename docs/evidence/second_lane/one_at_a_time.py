"""SEL-310: the planner before and after `dispatch.one_at_a_time`, over the headers of seldon's tasks since 2026-12-11.

Run from the repository root: python - < docs/evidence/second_lane/one_at_a_time.py
Each triple is: a code task running, a second code task filed next, and a task that changes no code filed after it, two
slots. Counted: launches of two code tasks together, and whether the third task gets the free slot. Then, for each line
of writes_edges.txt, whether the rule alone keeps the pair apart."""
import itertools
import random
from pathlib import Path

import yaml

from seldon.core import dispatch as D

block = yaml.safe_load(Path("seldon.yaml").read_text())["dispatch"]
NAMED, RES = block["one_at_a_time"], block.get("resources") or {}
code, other, alone = [], [], 0
for f in sorted(Path("cc_tasks").glob("2026-12-*.md")):
    if f.name < "2026-12-11" or any(w in f.name for w in ("_RESULT", "_ADDENDUM", "_OODA")):
        continue
    raw = D.parse_concurrency_headers(f.read_text(errors="replace"))
    c = D.parse_concurrency(raw["Exclusive"], raw["Touches"], RES)
    if c["error"] or c["exclusive"]:
        alone += 1
        continue
    (code if D._reached(c, RES, NAMED) else other).append({"task_id": f.name[11:].split("_")[0], "concurrency": c})
print(f"{len(code)} code tasks, {len(other)} that change no code, {alone} exclusive or with no readable header")

pairs = list(itertools.combinations(code, 2))
shares = {(a["task_id"], b["task_id"]): bool(D.touches_overlap(a["concurrency"], b["concurrency"], RES))
          for a, b in pairs}
print(f"before: {sum(not v for v in shares.values())} of {len(pairs)} pairs of code tasks share no path, so the planner would run them together")
# Every code task reaches a named path, so the rule holds each pair; the planner is asked for a sample of those it is new for.
new = random.Random(310).sample([(a, b) for a, b in pairs if not shares[a["task_id"], b["task_id"]]], 200)
both = sum(b["task_id"] in D.plan_launches([b], [a], 2, RES, one_at_a_time=NAMED)["launch"] for a, b in new)
print(f"after: {both} of 200 sampled pairs that share no path run together")

# The third task gets the slot unless it meets the RUNNING task itself. With a full reservation (what every other wait
# makes) the waiting code task stops it too, wherever those two share a path.
meets = {(a["task_id"], n["task_id"]): bool(D.touches_overlap(a["concurrency"], n["concurrency"], RES))
         for a in code for n in other}
free, stopped = 0, []
for a, b in pairs:
    for n in other:
        if not meets[a["task_id"], n["task_id"]]:
            free += 1
            if meets[b["task_id"], n["task_id"]]:
                stopped.append((a, b, n))
some = random.Random(310).sample(stopped, min(200, len(stopped)))
got = sum(n["task_id"] in D.plan_launches([b, n], [a], 2, RES, one_at_a_time=NAMED)["launch"] for a, b, n in some)
print(f"{free} triples where the third task meets nothing that runs; a full reservation would stop it in {len(stopped)}; "
      f"with the rule as built it takes the slot in {got} of {len(some)} sampled of those")

by_id = {r["task_id"]: r for r in code + other}
print("\nwrites_edges.txt, pair by pair, with no edge:")
for line in Path("docs/evidence/second_lane/writes_edges.txt").read_text().splitlines():
    a, b = line.split(":")[0].split()
    if "writes edge" not in line:
        continue
    d = D.plan_launches([by_id[b]], [by_id[a]], 2, RES, one_at_a_time=NAMED)["deferred"].get(b)
    print(f"{a} {b}: " + (f"held ({d['reason']}: {', '.join(d['overlap'])}); the edge is no longer needed" if d
                          else "NOT held; keep the edge"))
