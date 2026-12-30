"""SEL-370: one cold search, before and after, in one repository (`seconds.py <repository>`): wall and CPU seconds."""
import json
import os
import sys
import time
from pathlib import Path

import yaml

from seldon.core import recall as R
from seldon.core import recall_audit as RA

shared = yaml.safe_load(Path("seldon.yaml").read_text())
root = RA.registered_repositories(Path.cwd(), shared)[sys.argv[1]]
cfg = yaml.safe_load((root / "seldon.yaml").read_text())
block = {k: v for k, v in R.resolve_block(cfg["recall"], root).items() if k != "repositories"}
task = sorted(p for p in (root / "cc_tasks").glob("2026-*.md") if R.task_code(p.stem) and "_RESULT" not in p.name
              and "ADDENDUM" not in p.name)[-1]
out = {"repository": sys.argv[1], "task": task.stem[:40], "load": round(os.getloadavg()[0])}
for side, add in (("before", {}), ("after", {"repositories": shared["recall"]["repositories"]})):
    w, t = time.monotonic(), os.times()
    R.recall(root, {**cfg, "recall": {**block, **add}}, task.read_text(), task_stem=task.stem, use_served=False)
    u = os.times()
    out[side] = {"reads": len(R.repositories(root, {**cfg, "recall": {**block, **add}})),
                 "wall_s": round(time.monotonic() - w, 1), "cpu_s": round(sum(u[:4]) - sum(t[:4]), 1)}
print(json.dumps(out))
