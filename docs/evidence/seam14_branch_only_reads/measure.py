"""SEL-245 Part B: the branch-only read against tree_state's, interleaved, on the scaffold (make_project), so load
moves both alike. 200 rounds; each round times one `tree_state(p)["branch"]` (the base's site read) and one
`current_branch(p)` (the branch's), in alternating order. Run from the worktree root:
`python -m dotenv -f .env run -- python docs/evidence/seam14_branch_only_reads/measure.py`. Prints JSON."""
import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.getcwd())
from seldon.core import dispatch as D  # noqa: E402
from tests.dispatch_scaffold import make_project  # noqa: E402

ROUNDS = 200
p = make_project(Path(tempfile.mkdtemp(prefix="sel245_")))
old, new = [], []
for i in range(ROUNDS):
    pair = [("old", lambda: D.tree_state(p)["branch"]), ("new", lambda: D.current_branch(p))]
    if i % 2:
        pair.reverse()
    for name, fn in pair:
        t = time.perf_counter()
        fn()
        (old if name == "old" else new).append(time.perf_counter() - t)
assert D.tree_state(p)["branch"] == D.current_branch(p) == "main"
med_o, med_n = statistics.median(old), statistics.median(new)
print(json.dumps({"rounds": ROUNDS, "load": os.getloadavg(), "tree_state_branch_ms_median": round(1000 * med_o, 2),
                  "current_branch_ms_median": round(1000 * med_n, 2),
                  "saved_ms_a_site_median": round(1000 * (med_o - med_n), 2),
                  "saved_share": round(1 - med_n / med_o, 3)}, indent=1))
