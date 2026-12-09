"""Copy DIAG-004's read-only scripts into the task's evidence directory and write each one's output beside it."""
import shutil
import subprocess
from pathlib import Path

SRC = Path("/tmp/diag004")
DST = Path("/Users/brock/GitHub/seldon/.claude/worktrees/binary-baking-wozniak/docs/evidence/diag004")
(DST / "tools").mkdir(parents=True, exist_ok=True)
PY = "/opt/anaconda3/bin/python"
RUNS = [
    ("stuck.py", ["--rows"], "stuck_events.txt"),
    ("episodes.py", [], "episodes.txt"),
    ("passlog.py", [], "pass_log_refusals_since_12_06.txt"),
    ("promotions.py", [], "seldon_promotions_and_seldon_yaml.txt"),
    ("evaluated.py", [], "factory_passes_that_evaluated.txt"),
    ("lines.py", [], "fix_lines_and_lookups.txt"),
]
for script, args, out in RUNS:
    shutil.copy(SRC / script, DST / "tools" / script)
    r = subprocess.run([PY, str(SRC / script), *args], capture_output=True, text=True, timeout=540)
    head = f"$ python tools/{script} {' '.join(args)}".rstrip() + f"\n(exit {r.returncode})\n\n"
    (DST / out).write_text(head + r.stdout + (("\n[stderr]\n" + r.stderr[-2000:]) if r.stderr.strip() else ""))
    print(out, r.returncode, len(r.stdout.splitlines()), "lines")
shutil.copy(SRC / "count2.py", DST / "tools" / "count2.py")
# The count's own summary and only the rows that name a dirty tree (the whole CSV is 1,988 rows of other kinds).
import csv
rows = list(csv.DictReader(open(SRC / "count.csv", encoding="utf-8")))
keep = [x for x in rows if x.get("reason", "").startswith("dirty_tree") or "dirty_tree" in x.get("reason", "")]
with open(DST / "count_rows_reason_dirty_tree.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(keep)
print("count rows kept:", len(keep), "of", len(rows))
from collections import Counter
print(Counter((x["kind"], x["repo"]) for x in keep).most_common())
print(Counter((x["kind"], x["ended_by"][:40]) for x in keep).most_common())
