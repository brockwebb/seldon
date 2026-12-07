"""SEL-179 stop-condition-2 probe: would tests/test_dispatch_parallel_held.py pass with seldon opted in by a record
alone, when run where the gate runs (a worktree under .claude/worktrees/)? Read-only: writes only under /tmp."""
import sys
from pathlib import Path
from types import SimpleNamespace

import yaml

WT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(WT))
from seldon.core import qc  # noqa: E402

line = ("last 7 days: 40 launch(es), wait median 3.4 h, p80 6.1 h, 2 over 24 h; 30 merged, "
        "3 merge-blocked (9% of finishes)")
data = {"rationale": {"anchor": "AD-037-R9"}, "scope": ["seldon"], "statement": line, "date": "2026-12-07"}
rec = SimpleNamespace(id="seldon:SCRATCH", status="accepted", get=data.get)
readings = qc.parallel_readings([rec])
print("qc loaded from:", qc.__file__)
print("readings keys:", sorted(readings))

cfg = yaml.safe_load((WT / "seldon.yaml").read_text(encoding="utf-8"))
cfg["dispatch"]["max_parallel"] = 2

# 1. This worktree's seldon.yaml as the portfolio test globs it (SELDON.parent / "*/seldon.yaml").
print("worktree yaml at 2:", qc.parallel_findings(WT / "seldon.yaml", readings, cfg))
# 2. The same contents at a path whose parent is named seldon (the primary after merge).
d = Path("/tmp/sel179/scratch/seldon")
d.mkdir(parents=True, exist_ok=True)
(d / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
print("dir named seldon at 2:", qc.parallel_findings(d / "seldon.yaml", readings))

sibs = [p for p in sorted(WT.parent.glob("*/seldon.yaml"))
        if isinstance((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("dispatch"), dict)]
print("dispatch blocks the test globs from this worktree:", len(sibs))
for p in sibs:
    print("  ", p.parent.name, (yaml.safe_load(p.read_text(encoding="utf-8"))["dispatch"]).get("max_parallel"))
