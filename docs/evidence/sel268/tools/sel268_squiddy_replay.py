"""SEL-268 replay over squiddy's record (read in squiddy's primary, nothing copied): run carry_forward with SQ-230's
committed table as `previous` and SQ-235's hand-recorded table as the new rows, in squiddy's own repository."""
import json
import subprocess
from pathlib import Path

from seldon.core import gate_reach as GR

SQ = Path.home() / "GitHub" / "squiddy"
new_path = SQ / "docs/evidence/sq235/data/reach_table_recorded.json.gz"
new = GR.read_table(new_path)
# SQ-230's committed table, as it stood at the commit SQ-235 compared with (a1334333's table, read from git).
cmap_table = "state/reach_table.json.gz"
blob = subprocess.run(["git", "-C", str(SQ), "log", "--format=%H", "-n", "40", "--", cmap_table],
                      capture_output=True, text=True, check=True).stdout.split()
prev = None
for sha in blob:
    raw = subprocess.run(["git", "-C", str(SQ), "show", f"{sha}:{cmap_table}"], capture_output=True, check=True).stdout
    p = Path("/tmp/sel268_sq_prev.json.gz")
    p.write_bytes(raw)
    t = GR.read_table(p)
    if t.commit.startswith("a1334333"):
        prev = t
        print("previous: squiddy table committed in", sha[:10], "recorded on", t.commit[:10], "recorder", t.recorder)
        break
assert prev is not None, "SQ-230's table recorded on a1334333 not found in the table's last 40 commits"
print("new: SQ-235 hand table recorded on", new.commit[:10], "recorder", new.recorder)
rows = {u: {"reach": r["reach"]} for u, r in new.units.items()}
carried, carry = GR.carry_forward(prev, rows, tree=SQ, commit=new.commit, version=new.recorder)
print("as the rule runs (version = the new table's recorder):", json.dumps(carry, sort_keys=True))
# The blob rule alone, with the recorder check met, to show what it would carry once both tables share a recorder.
carried2, carry2 = GR.carry_forward(prev, rows, tree=SQ, commit=new.commit, version=prev.recorder)
print("blob rule alone (recorder check met):", json.dumps(carry2, sort_keys=True))
for u in sorted(carried2):
    print(" ", u, json.dumps(carried2[u], sort_keys=True))
