"""SEL-112 Part A step 4: what both sweeps would remove in a checkout, and how many GB those trees hold. Removes nothing.

    python scripts/sel112_sweep_dry_run.py <project_dir> [--out <json>]

Runs `sweep(dry_run=True)` and `sweep_stale_kept(dry_run=True)` (AD-034-R54) against the checkout's own event store
and graph, sizes each candidate tree with `du -sk` (allocated KiB, so a symlinked link counts as the link), and also
sizes every worktree `git worktree list` names, so the reading says what stays as well as what would go. Release clones
under SELDON_RELEASES_HOME are not worktrees and are not counted (SEL-112 ADDENDUM 01 amendment 3).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def kib(path: Path) -> int:
    r = subprocess.run(["du", "-sk", str(path)], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        raise SystemExit(f"du failed on {path}: {r.stderr.strip()}")
    return int(r.stdout.split()[0])


def _rel(p: Path, project: Path) -> str:
    """A worktree's path relative to the checkout when it is inside it (no home directory in the evidence)."""
    try:
        return p.resolve().relative_to(project).as_posix()
    except ValueError:
        return p.name


def worktrees(project: Path) -> list:
    out = subprocess.run(["git", "-C", str(project), "worktree", "list", "--porcelain"], capture_output=True,
                         text=True, check=True).stdout
    paths = [Path(ln[len("worktree "):]) for ln in out.splitlines() if ln.startswith("worktree ")]
    return [p for p in paths if p.resolve() != project.resolve()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--out")
    a = ap.parse_args()
    project = Path(a.project_dir).resolve()

    from seldon.commands import dispatch_worktree as W
    from seldon.config import get_neo4j_driver, load_project_config
    config = load_project_config(project)
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    try:
        merged = W.sweep(project, dry_run=True)
        stale = W.sweep_stale_kept(project, driver, database, dry_run=True)
    finally:
        driver.close()

    rows = []
    for kind, recs in (("merged", merged), ("stale_kept", stale)):
        for r in recs:
            rows.append({"sweep": kind, "worktree": r["worktree"], "branch": r["branch"],
                         "branch_kept": r["branch_kept"], "task_state": r.get("task_state"),
                         "kib": kib(project / r["worktree"])})
    would = {(project / r["worktree"]).resolve() for r in rows}
    every = [{"worktree": _rel(p, project), "kib": kib(p), "would_remove": p.resolve() in would}
             for p in worktrees(project)]
    total_kib = sum(r["kib"] for r in rows)
    reading = {"project": project.name, "would_remove": len(rows), "would_remove_gb": round(total_kib / 1024 ** 2, 2),
               "by_sweep": {k: sum(1 for r in rows if r["sweep"] == k) for k in ("merged", "stale_kept")},
               "branches_kept": sum(1 for r in rows if r["branch_kept"]),
               "worktrees_listed": len(every), "worktrees_gb": round(sum(e["kib"] for e in every) / 1024 ** 2, 2),
               "rows": rows, "every_worktree": every}
    text = json.dumps(reading, indent=2)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in reading.items() if k not in ("rows", "every_worktree")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
