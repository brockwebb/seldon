"""SEL-344 Part A step 6: the 24 relaunches under the new rule, on copies of their records.

For each repository named by `count.py`'s rows: a shared clone under `--scratch` (the repository itself is only read), and
in it, for each block, the kept branch in a worktree of its own name. The rule's own code (`redrive.kept_route`,
`interruption.resume_plan`) is then asked, with the records as they stood when the relaunch started, twice:

- `filed`: main as it was, with the addendum the check-in had filed;
- `no addendum`: the same without the addenda filed after the block, with the reason the next pass would find.

Beside the second answer stands whether the kept commits apply to that main without a conflict (`git replay`), and
whether the relaunch changed anything beyond carrying them. The scratch directory is removed at the end.

    PYTHONPATH=<this checkout> python replay.py --scratch "$TMPDIR/replay" --out replay_rows.json
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from count import REPOS, events_of, git, moment, relaunches

from seldon.core import interruption as INT
from seldon.core import redrive as RD


def run(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} in {cwd}: {r.stderr.strip()[:400]}")
    return r.stdout.strip()


def main_at(repo: Path, stamp: str) -> str:
    """Main's first-parent commit at `stamp`."""
    for line in run(repo, "log", "main", "--first-parent", "--format=%H %cI").splitlines():
        sha, when = line.split(" ", 1)
        if moment(when) <= moment(stamp):
            return sha
    raise SystemExit(f"{repo.name}: main has no commit at {stamp}")


def applies(clone: Path, main: str, branch: str) -> bool | None:
    fork = run(clone, "merge-base", main, branch)
    r = subprocess.run(["git", "-C", str(clone), "replay", "--onto", main, f"{fork}..{branch}"],
                       capture_output=True, text=True, errors="replace")
    return {0: True, 1: False}.get(r.returncode)


def of_repo(repo: Path, scratch: Path, since: str, until: str) -> list:
    events = events_of(repo)
    todo = relaunches(events, since, until)
    if not todo:
        return []
    clone = scratch / repo.name
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(repo), str(clone)], check=True)
    out = []
    for r in todo:
        fp, launch = r["block"]["payload"], r["launch"]
        main, branch = main_at(repo, launch["timestamp"]), fp["branch"]
        run(clone, "worktree", "prune")
        run(clone, "update-ref", "refs/heads/replay-main", main)
        wt = clone / fp["worktree"]
        shutil.rmtree(wt, ignore_errors=True)
        run(clone, "worktree", "prune")
        # No checkout: the rule reads the tree's branch, never its files.
        run(clone, "worktree", "add", "-q", "--no-checkout", "-B", branch, str(wt), f"origin/{branch}")
        config = yaml.safe_load(git(repo, "show", f"{main}:seldon.yaml") or "") or {}
        block = config.get("dispatch") or {}
        tier = bool(block.get("gate_command")) or (block.get("gate_record") or {}).get("at") == "scheduled"
        before = [e for e in events if str(e.get("timestamp") or "") < str(r["redrive"]["timestamp"])
                  and (e.get("payload") or {}).get("task_id") == fp["task_id"]]
        filed = RD.kept_route(clone, before, fp["task_id"], main="replay-main", full_tier=tier)
        plan = INT.resume_plan(clone, [*before, r["redrive"]], fp["task_id"])
        # What the rule says when nobody files an addendum: main's own state, less that reading.
        need = RD._needs_work(fp.get("merge") or {}, tier)
        out.append({"repo": repo.name, "task_id": fp["task_id"][:8], "block_event": r["block"]["event_id"],
                    "filed": filed["route"], "resumes_in_kept_tree": bool(plan),
                    "no_addendum": RD.ROUTE_SESSION if need else RD.ROUTE_MERGE, "no_addendum_why": need,
                    "applies_to_main": applies(clone, main, branch)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scratch", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--since", default="2026-12-12")
    ap.add_argument("--until", default="2026-12-28")
    ap.add_argument("--github", type=Path, default=Path.home() / "GitHub")
    a = ap.parse_args()
    a.scratch.mkdir(parents=True)           # refuses a directory that is there: it is removed below
    try:
        with ThreadPoolExecutor(3) as pool:
            rows = [x for part in pool.map(lambda n: of_repo(a.github / n, a.scratch, a.since, a.until), REPOS)
                    for x in part]
    finally:
        shutil.rmtree(a.scratch)
    a.out.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    for k in ("filed", "resumes_in_kept_tree", "no_addendum"):
        seen = [str(x[k]) for x in rows]
        print(k, {v: seen.count(v) for v in sorted(set(seen))})
    clean = [x for x in rows if x["no_addendum"] == RD.ROUTE_MERGE and x["applies_to_main"]]
    print(f"{len(rows)} rows; {len(clean)} would go to the merge path with no addendum and apply to main cleanly")


if __name__ == "__main__":
    main()
