"""What the sweeps would remove in each repository with a `dispatch:` block, by their own dry run (SEL-283 step 5).

    python -m dotenv -f .env run -- env PYTHONPATH=. python docs/evidence/task_scratch/tools/dry_run.py <folder of repositories>

Reads each repository's event store, git and graph; removes nothing and records nothing. The two calls that could (the
worktree removal and the event append) are replaced by ones that raise, so a dry run that wrote would fail here."""
import os
import sys
from pathlib import Path

import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.config import get_neo4j_driver, load_project_config
from seldon.core import dispatch as D


def refuse(*a, **k):
    raise RuntimeError("the dry run tried to write")


W.WT.remove = refuse
S._emit = refuse
D.remove_scratch = refuse

for root in sorted(p.parent for p in Path(sys.argv[1]).glob("*/seldon.yaml")):
    if not (yaml.safe_load((root / "seldon.yaml").read_text(encoding="utf-8")) or {}).get("dispatch"):
        continue
    print(f"\n## {root.name}", flush=True)
    os.chdir(root)
    try:
        config = load_project_config()
        driver = get_neo4j_driver(config)
        try:
            db = config["neo4j"]["database"]
            got = W.sweep(root, dry_run=True) + W.sweep_stale_kept(root, driver, db, dry_run=True)
            got += W.sweep_scratch(root, dry_run=True, state_of=lambda t: S._state_of(driver, db, t), going=got)
        finally:
            driver.close()
    except Exception as exc:                                                    # noqa: BLE001  (said, and the next read)
        print(f"NOT READ: {type(exc).__name__}: {str(exc)[:300]}", flush=True)
        continue
    for r in got:
        print("WOULD REMOVE", r.get("scratch") or r["worktree"], "|", r.get("reason", "landed"), "|", r.get("task_state"),
              "| commits beyond main", r.get("commits_beyond_main"), "| ignored", len(r.get("discarded_ignored") or []),
              "| task", r["task_id"][:8], flush=True)
    print(f"{len(got)} would be removed", flush=True)
