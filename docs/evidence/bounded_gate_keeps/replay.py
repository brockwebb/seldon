"""SEL-303: what a gate keeps of the tests known to reach a change when part of the reach table was refused.

`python replay.py <clone of seldon, disposable> <commits> <share refused>`, with PYTHONPATH naming the seldon code to
judge. For each of the newest <commits> first-parent commits that changed one of seldon's own code files and whose parent
is planned from the table, the committed table is spoiled (that share of its rows refused, their pairs held, as a
recording cut by an outage leaves it) and the commit is planned against its parent. Printed per commit: the test files the
whole table selects by reach, and how many of them the plan runs, beside the
files new to the table and the refused files that nothing connects to the change. No test is run. The checkout is moved about: never give
it a real one.
"""
import json
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR

repo, wanted, share = Path(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])


def git(*a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout.strip()


head = git("rev-parse", "origin/HEAD") if len(sys.argv) < 5 else sys.argv[4]
block = yaml.safe_load(git("show", f"{head}:seldon.yaml"))["dispatch"]
cfg = GP.load_gate_config(block["gate"], block["gate_command"])
(repo / ".replay_table").write_bytes(subprocess.run(
    ["git", "-C", str(repo), "show", f"{head}:{cfg['coverage_map']['table']}"], capture_output=True, check=True).stdout)
t = GR.read_table(repo / ".replay_table")
(repo / ".replay_table").unlink()
units = sorted(t.units)
out = set(random.Random(303).sample(units, int(len(units) * share)))


def spoiled(refuse):
    path = repo.parent / f"table_{'spoiled' if refuse else 'whole'}_{repo.name}.gz"
    GR.write_table(path, commit=t.commit, recorder=t.recorder, copies=t.copies, code_roots=t.code_roots,
                   test_roots=t.test_roots, source="SEL-303 replay", row_format=t.row_format, later=t.later,
                   units={u: r for u, r in t.units.items() if u not in refuse},
                   refused_rows={u: "timeout" for u in refuse}, held_reach={u: t.units[u]["reach"] for u in refuse})
    return GR.read_table(path)


whole, bad = spoiled(set()), spoiled(out)
real_index, index = GR.name_index, {}


def one_index(table, tree):
    """The name index of the commit checked out, built once from the whole table: it holds every file either plan asks."""
    sha = git("rev-parse", "HEAD")
    if sha not in index:
        index.clear()
        index[sha] = real_index(whole, tree)
    return index[sha]


GR.name_index = one_index
now = datetime.now(timezone.utc)
# Main's whole run was an hour ago, so no file is stale and none has failed: what is left is the table's own order.
events = [{"event_type": GP.EVENT_GATE_RUN, "event_id": "g", "timestamp": now.isoformat(),
           "payload": {"tier": "full", "outcome": "pass", "tests_run": 1, "call_site": "scheduled"}}]
rows = []
for sha in git("rev-list", "--first-parent", "--no-merges", "-n", "400", head).split():
    if len(rows) >= wanted:
        break
    names = git("diff", "--name-only", f"{sha}^", sha).split("\n")
    if not any(n.startswith("seldon/") and n.endswith(".py") for n in names):
        continue
    git("checkout", "-q", "-f", "--detach", sha)
    plans = []
    for table in (whole, bad):
        GR.load = lambda *a, _t=table, **k: (_t, [])
        plans.append(GP.plan(repo, cfg, base=f"{sha}^", gate_command="true", events=events, branch=sha[:8], now=now))
    a, b = plans
    changed = set(a["always"]["changed_tests"])
    known = (set(a["tests"]) | set(a["budget"]["left_out"])) - set(a["always"].get("not_in_table") or []) - changed \
        if a.get("budget") else set()
    if not known or a["owed"]:
        continue
    ran, new = set(b["tests"]), set(a["always"].get("not_in_table") or [])
    rows.append({"commit": sha[:8], "known": len(known), "ran_whole_table": len(known & set(a["tests"])),
                 "ran": len(known & ran), "ran_new": len(ran & new - changed),
                 "ran_refused_unknown": len(ran - known - changed - new), "budget_s": cfg["budget"]["seconds"]})
    print(json.dumps(rows[-1]), flush=True)
print(json.dumps({"commits": len(rows), "refused": len(out), "of": len(units),
                  **{k: sum(r[k] for r in rows) for k in ("known", "ran_whole_table", "ran", "ran_new",
                                                 "ran_refused_unknown")}}))
