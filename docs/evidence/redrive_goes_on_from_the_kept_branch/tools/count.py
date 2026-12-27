"""SEL-344 Part A step 1: every relaunch of a redriven merge block since 2026-12-12, from the six event stores.

Read-only: reads each repository's event store and its git objects, writes one JSON file, and changes no repository.
One row per relaunch: the block, the redrive, whether the launch resumed, the tokens it spent, the addenda that landed on
main between the block and the relaunch's launch, and what the relaunch's branch holds that the kept branch did not,
file by file, the task's own RESULT aside.

    python count.py --since 2026-12-12 --until 2026-12-28 --out rows.json [--github ~/GitHub] [--repo factory ...]
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path

REPOS = ("factory", "seldon", "squiddy", "critical-thinking-ai", "arnold", "icsp_notebook")
#: Where a store is: tracked at the root, or under the git common directory (AD-040-R1).
STORES = ("seldon_events.jsonl", ".git/seldon/events.jsonl")


def moment(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def git(repo: Path, *args: str) -> str | None:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else None


def events_of(repo: Path) -> list:
    store = next((repo / s for s in STORES if (repo / s).exists()), None)
    if store is None:
        raise SystemExit(f"no event store in {repo}")
    out = []
    with store.open(encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError as exc:
                    raise SystemExit(f"{store}:{n}: unreadable line: {exc}") from exc
    return sorted(out, key=lambda e: str(e.get("timestamp") or ""))


def relaunches(events: list, since: str, until: str) -> list:
    """`{block, redrive, launch, finish}` for each redrive whose task's newest finish was `merge_blocked`, relaunched,
    and finished again."""
    last, open_, out, removed = {}, {}, [], {}
    for e in events:
        p, kind = e.get("payload") or {}, e.get("event_type")
        tid = p.get("task_id")
        if kind == "dispatch_finished":
            row = open_.pop(tid, None)
            if row and row.get("launch"):
                out.append({**row, "finish": e})
            last[tid] = e
        elif kind == "worktree_removed":
            removed.setdefault(p.get("worktree"), e["timestamp"])
        elif (kind == "dispatch_redrive" and since <= str(e["timestamp"]) < until
              and ((last.get(tid) or {}).get("payload") or {}).get("outcome") == "merge_blocked"):
            open_[tid] = {"block": last[tid], "redrive": e}
        elif kind == "dispatch_launched" and tid in open_:
            open_[tid]["launch"] = e
    for r in out:
        r["kept_removed_at"] = removed.get(r["block"]["payload"].get("worktree"))
    return out


def change(repo: Path, a: str, b: str) -> dict:
    """`{path: (added lines, removed lines)}` of the diff a..b, each side sorted, so a rebase leaves it the same."""
    text = git(repo, "diff", "--no-renames", "--no-color", "-U0", "--text", a, b)
    out, cur = {}, None
    for line in (text or "").splitlines():
        if line.startswith("diff --git "):
            cur = out.setdefault(line.split(" b/", 1)[-1], ([], []))
        elif cur is None or line.startswith(("+++", "---", "@@", "index ", "new file", "deleted file")):
            continue
        elif line.startswith("+"):
            cur[0].append(line[1:])
        elif line.startswith("-"):
            cur[1].append(line[1:])
    return {k: (sorted(v[0]), sorted(v[1])) for k, v in out.items()}


def branch_change(repo: Path, tip: str, main: str) -> dict | None:
    """What `tip` changed since it left main's first-parent line as it stood before the tip landed on it."""
    if git(repo, "cat-file", "-e", f"{tip}^{{commit}}") is None:
        return None
    log = (git(repo, "reflog", "show", "--format=%H", main) or "").split()
    if tip in log[:-1]:
        fork = log[log.index(tip) + 1]              # the fast-forward's other side
    else:
        fork = (git(repo, "merge-base", tip, main) or "").strip()
        if fork == git(repo, "rev-parse", tip).strip():
            return None
    return change(repo, fork, tip)


def row(repo: Path, r: dict) -> dict:
    bp, fp, lp = r["block"]["payload"], r["finish"]["payload"], r["launch"]["payload"]
    merge, stem = bp.get("merge") or {}, Path(bp["source_file"]).stem
    at, launched = r["block"]["timestamp"], r["launch"]["timestamp"]
    listed = (git(repo, "log", "main", "--first-parent", "--format=%H%x09%cI", "--name-only", "--diff-filter=A",
                  "-m", "--", f"cc_tasks/{stem}_ADDENDUM*.md") or "").splitlines()
    addenda, when = [], None
    for line in listed:
        if "\t" in line:
            when = line.split("\t")[1]
        elif line.strip():
            if moment(at) <= moment(when) <= moment(launched):
                addenda.append(line.strip())
    kept = branch_change(repo, bp["branch"], "main") if bp.get("branch") else None
    done = (fp.get("merge") or {}).get("commit") or fp.get("branch")
    new = branch_change(repo, done, "main") if done else None
    ignore = {bp.get("result_path"), "seldon_events.jsonl"}
    diff = None
    if kept is not None and new is not None:
        diff = {"only_kept": sorted(set(kept) - set(new) - ignore), "only_new": sorted(set(new) - set(kept) - ignore),
                "changed": sorted(p for p in set(kept) & set(new) - ignore if kept[p] != new[p])}
    spend = fp.get("spend") or {}
    return {"repo": repo.name, "task_id": bp["task_id"], "stem": stem, "reason": merge.get("reason"),
            "red_class": (merge.get("red_class") or {}).get("class"), "files": merge.get("files"),
            "failed_files": (merge.get("gate") or {}).get("failed_files"),
            "blocked_at": at, "block_event": r["block"]["event_id"], "kept": bp.get("worktree"),
            "kept_branch": bp.get("branch"), "kept_on_disk_at_launch": bool(bp.get("worktree")) and not (r["kept_removed_at"] and r["kept_removed_at"] < launched),
            "result_present": bp.get("result_present"), "stop_gate": (bp.get("stop_gate") or {}).get("verdict"),
            "redriven_at": r["redrive"]["timestamp"], "by": r["redrive"]["payload"].get("by"),
            "launched_at": launched, "resumed": bool(lp.get("resume")), "new": fp.get("worktree"),
            "finished_at": r["finish"]["timestamp"], "outcome": fp.get("outcome"),
            "outcome_reason": (fp.get("merge") or {}).get("reason"),
            "tokens": spend.get("actual"), "addenda": addenda,
            "beyond_kept": diff}


def public(r: dict) -> dict:
    """The row as this public repository may hold it: another repository's row keeps ids, times and counts, and loses every
    name (its task's, its files', its addenda's)."""
    if r["repo"] == "seldon":
        return r
    out = {k: v for k, v in r.items() if k not in ("stem", "kept", "kept_branch", "new")}
    out["task_id"] = r["task_id"][:8]
    for k in ("files", "failed_files", "addenda"):
        out[k] = len(r[k] or [])
    if r["beyond_kept"] is not None:
        out["beyond_kept"] = {k: len(v) for k, v in r["beyond_kept"].items()}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--github", type=Path, default=Path.home() / "GitHub")
    ap.add_argument("--repo", action="append")
    ap.add_argument("--with-names", action="store_true", help="keep the private repositories' names (never commit it)")
    a = ap.parse_args()
    rows = []
    for name in a.repo or REPOS:
        repo = a.github / name
        rows += [row(repo, r) for r in relaunches(events_of(repo), a.since, a.until)]
    a.out.write_text(json.dumps(rows if a.with_names else [public(r) for r in rows], indent=1) + "\n", encoding="utf-8")
    print(f"{len(rows)} relaunches of {len({x['task_id'] for x in rows})} tasks; "
          f"{sum(not x['resumed'] for x in rows)} in a new tree; "
          f"{sum(x['outcome'] == 'merged' for x in rows)} merged; {sum(x['tokens'] or 0 for x in rows)} tokens; "
          f"{sum(x['kept_on_disk_at_launch'] for x in rows)} kept trees on disk at the relaunch; "
          f"{sum(bool(x['addenda']) for x in rows)} with an addendum filed since the block")


if __name__ == "__main__":
    main()
