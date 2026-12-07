"""SEL-183: run reach_share.py for the functions the prediction names, against SEL-175's and SEL-172's JUnit."""
import glob
import os
import subprocess
import sys

D = os.path.join(os.environ["SELDON_PRIMARY_CHECKOUT"], "logs", "dispatch")
J175 = glob.glob(f"{D}/2026-12-06_SEL-175_*.junit.xml")[0]
J172 = glob.glob(f"{D}/2026-12-06_SEL-172_*20261207T145251Z*.junit.xml")[0]
tool = "docs/evidence/sel183/tools/reach_share.py"
moved = "docs/evidence/sel183/data/moved_plan_launches.txt"
runs = [(J175, "seldon/core/dispatch.py", "plan_launches", moved), (J172, "seldon/core/dispatch.py", "plan_launches", moved)]
for f in ("fifo", "finished_first", "touches_overlap", "parse_network", "advance_stuck", "static_checks", "evaluate",
          "load_dispatch_config"):
    runs.append((J175, "seldon/core/dispatch.py", f, None))
for p, f in (("seldon/core/controls.py", "try_limits"), ("seldon/core/qc.py", "parallel_records"),
             ("seldon/commands/dispatch.py", "_pass"), ("seldon/commands/dispatch.py", "_controls_gate"),
             ("seldon/commands/dispatch_worktree.py", "finish_session"),
             ("seldon/commands/dispatch_worktree.py", "_merge")):
    runs.append((J175, p, f, None))
for j, p, f, m in runs:
    argv = [sys.executable, tool, "state/reach_table.json.gz", j, p, f] + ([m] if m else [])
    print(f"$ reach_share {p}:{f} {'(moved: ' + m + ')' if m else ''}")
    print(subprocess.run(argv, capture_output=True, text=True, check=True).stdout)
