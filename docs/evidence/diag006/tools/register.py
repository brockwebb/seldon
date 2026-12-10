"""DIAG-006, read-only. The class `kind:merge_blocked:regate_red` as factory's register holds it:
its summary fields, every instance (repository, task, time, code, store line) and every fix line.
Writes stdout only, and with --json the class's own record to the path given (aim it outside factory).
    /opt/anaconda3/bin/python register.py [--json <out>]
"""
import json
import sys
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
KEY = "kind:merge_blocked:regate_red"

reg = json.loads((FACTORY / "state/failure_classes.json").read_text())
print("register top-level keys:", sorted(reg.keys()))
for k in sorted(reg.keys()):
    if k != "classes":
        print(f"  {k}: {json.dumps(reg[k])[:300]}")
classes = reg.get("classes") or []
if isinstance(classes, dict):
    classes = list(classes.values())
found = None
for c in classes:
    keys = c.get("keys") or [c.get("key")]
    if KEY in keys:
        found = c
        break
if found is None:
    raise SystemExit(f"class {KEY} not in the register")
for k, v in found.items():
    if isinstance(v, list) and v and isinstance(v[0], dict):
        print(f"{k}: {len(v)} rows")
        for row in v:
            print("   ", json.dumps(row, sort_keys=True)[:700])
    else:
        print(f"{k}: {json.dumps(v)[:900]}")
if "--json" in sys.argv:
    Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(found, indent=1))
