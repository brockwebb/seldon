"""DIAG-004, read-only. Before filing: the lookups each fix's line copies (with --repo), the per-task ceiling, and how
many register classes are, like kind:refused:dirty_tree, started by a fix's line and hold no failure event."""
import json
import re
import subprocess
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
PY = "/opt/anaconda3/bin/python"
for repo in ("factory", "seldon"):
    r = subprocess.run([PY, "scripts/failure_classes.py", "lookup", "kind:refused:dirty_tree", "--repo", repo],
                       cwd=FACTORY, capture_output=True, text=True)
    print(f"=== lookup kind:refused:dirty_tree --repo {repo} (exit {r.returncode})")
    print("\n".join(l[:330] for l in (r.stdout + r.stderr).splitlines()[:4]))

for f in ("scripts/coordinator_tick.yaml",):
    for n, line in enumerate((FACTORY / f).read_text().splitlines(), 1):
        if re.search(r"filed_task_max_tokens|writing_checks", line):
            print(f"{f}:{n}: {line[:200]}")

reg = json.load(open(FACTORY / "state/failure_classes.json"))
print("register built", reg["generated"])
rows = []
for c in reg["classes"]:
    if c.get("line_started") and c["instances"] == 0:
        rows.append((c["id"], c["fixes"], bool(c.get("cause")), c.get("diagnoses") or []))
print(f"classes a fix's line started that hold 0 failure events: {len(rows)} of {len(reg['classes'])} classes; "
      f"of {sum(1 for c in reg['classes'] if c.get('line_started'))} line-started classes")
for r_ in sorted(rows, key=lambda x: -x[1]):
    print(f"  {r_[0]} | fixes {r_[1]} | cause stated {r_[2]} | diagnoses {', '.join(r_[3]) or '-'}")
