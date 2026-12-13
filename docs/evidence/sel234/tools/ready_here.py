"""SEL-234: run factory plans.ready() over this branch's plans, resolving codes from `seldon task list --all`."""
import re, subprocess, sys
from pathlib import Path
sys.path.insert(0, "/Users/brock/GitHub/factory/scripts")
import plans as P
cfg = P.load_config(Path("/Users/brock/GitHub/factory/scripts/plans.yaml"))
out = subprocess.run(["seldon", "task", "list", "--all"], capture_output=True, text=True, check=True).stdout
state = {}
for ln in out.splitlines():
    m = re.match(r"^\W*([0-9a-f]{8})\s+(\S+)\s+.*?\b([A-Z][A-Za-z]*-\d+[A-Za-z0-9]*):", ln)
    if m:
        state[m.group(3)] = m.group(2); state[m.group(1)] = m.group(2)
resolve = lambda proj, task: state.get(task) if proj is None else None
for f in sorted(Path("cc_tasks/plans").glob("*.md")):
    plan = P.parse(f.read_text(), cfg, str(f))
    print(f"{f.name}")
    for it, ref, st in P.filed_states(plan, resolve):
        print(f"  filed {it.id} {ref} {st}")
    r = P.ready(plan, resolve, cfg)
    print("  ready:", ", ".join(f"{i.id} ({i.line[:60]})" for i in r) or "none")
    held = [i.id for i in plan.items.values() if i.filed_as is None and any(w.kind == "condition" for w in i.waits)]
    print("  held by a quoted condition:", ", ".join(held) or "none")
    for it, states, deps in P.ended_undone(plan, resolve, cfg, ["proposed", "in_progress", "blocked"]):
        print("  ended undone:", it.id, states, deps)
