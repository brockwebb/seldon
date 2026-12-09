"""DIAG-004 relaunch: copy this launch's read-only scripts into the evidence directory and write each one's output
beside them (first line the command). `.txt`, because `*.log` under docs/evidence/ is gitignored."""
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path("/tmp/diag004r")
DST = Path(sys.argv[1]) / "docs" / "evidence" / "diag004" / "relaunch"
(DST / "tools").mkdir(parents=True, exist_ok=True)
PY = "/opt/anaconda3/bin/python"
RUNS = [
    ("passlog2.py", [], "pass_log_runs_every_repository.txt"),
    ("episode9.py", [], "episode_9_squiddy.txt"),
    ("dead_holders.py", [], "dead_holders.txt"),
    ("cutover.py", [], "stores_still_tracked_and_open_cut_over_tasks.txt"),
    ("states.py", [], "states_of_the_fixes_and_lookup.txt"),
    ("evaluated.py", [], "factory_passes_that_evaluated.txt"),
    ("stuck.py", [], "stuck_events_summary.txt"),
]
for script, args, out in RUNS:
    shutil.copy(SRC / script, DST / "tools" / script)
    r = subprocess.run([PY, str(SRC / script), *args], capture_output=True, text=True, timeout=540)
    head = f"$ python tools/{script} {' '.join(args)}".rstrip() + f"\n(exit {r.returncode})\n\n"
    (DST / out).write_text(head + r.stdout + (("\n[stderr]\n" + r.stderr[-2000:]) if r.stderr.strip() else ""))
    print(out, r.returncode, len(r.stdout.splitlines()), "lines")
shutil.copy(SRC / "keep2.py", DST / "tools" / "keep2.py")
