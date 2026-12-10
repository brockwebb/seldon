"""What R56's budget would have done to the five slice-only replayed plans had it read the stale table's unit seconds."""
import subprocess, sys
from pathlib import Path
import yaml
from seldon.core import gate_plan as GP, gate_reach as GR
clone = Path("/tmp/sel209/clone")
for task, fork, commit in [l.split() for l in sys.stdin if l.strip()]:
    subprocess.run(["git", "checkout", "-q", "--force", "--detach", commit], cwd=clone, check=True)
    conf = yaml.safe_load((clone / "seldon.yaml").read_text())["dispatch"]
    g = GP.load_gate_config(conf.get("gate"), conf.get("gate_command"))
    p = GP.plan(clone, g, base=fork, gate_command=conf.get("gate_command"), events=[])
    t = GR.read_table(clone / g["coverage_map"]["table"])
    s = sum(t.seconds.get(f, 0.0) for f in p["tests"])
    held = sum(1 for f in p["tests"] if f in t.units)
    print(f"task {task} {p['tier']} files {len(p['tests'])} (held by the table {held}) unit seconds {s:.1f}; "
          f"budget {g['budget']['seconds'] if g.get('budget') else None}: binds {bool(g.get('budget')) and s > g['budget']['seconds']}")
