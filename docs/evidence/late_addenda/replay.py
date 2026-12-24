"""Which past finishes would SEL-287's rule have named an undelivered addendum on? Read only.

For every `dispatch_finished` of a task that has an addendum, in every registered repository, this calls the rule
itself (`seldon.core.dispatch.addenda_not_given`) on that repository's event store and git history, with `main` as it
stood at that finish: the merge's own commit when the finish landed, else the newest commit on main by then. What the
old records do not hold is supplied as the rule would have recorded it: `merge.addenda_written` is read from the
finish's `undeclared_writes`. The result is set beside the late rows of factory's `docs/evidence/fac546/opened.csv`.

Usage: PYTHONPATH=. python docs/evidence/late_addenda/replay.py <GitHub dir> <opened.csv>  -> named.csv, and stdout
One process per repository.
"""
import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

from seldon.core import dispatch as D
from seldon.core.events import read_events
from seldon.core.stations import finish_landed

HERE = Path(__file__).resolve().parent
REPOS = ("seldon", "factory", "hazbrief-mcp", "squiddy", "ai-readiness-kg", "critical-thinking-ai", "icsp_notebook",
         "arnold", "aacps-ai-policy")


def replay(root: str, name: str) -> dict:
    repo = Path(root) / name
    # Only the records the rule reads: it goes through the list once per finish.
    events = [e for e in read_events(repo)
              if e.get("event_type") in (D.EVENT_LAUNCHED, D.EVENT_FINISHED, "dispatch_worktree_named")]
    out = {"repo": name, "finishes": 0, "read": 0, "named": [], "errors": [], "last_finish": {}}
    with_addenda = {}
    # main's commits, newest first, read once: one `git rev-list --before` per finish is a walk each.
    history = [(sha, int(ct)) for sha, ct in
               (ln.split() for ln in D.git(repo, "log", "--format=%H %ct", "main").stdout.splitlines())]
    for e in events:
        if e.get("event_type") != D.EVENT_FINISHED:
            continue
        p, at = e["payload"], e["timestamp"]
        out["finishes"] += 1
        src = p.get("source_file")
        if not src:
            continue
        stem = Path(src).stem
        out["last_finish"][stem] = [at, p.get("outcome")]
        if stem not in with_addenda:
            with_addenda[stem] = bool(D.addenda_on(repo, "main", src))
        if not with_addenda[stem]:
            continue
        merge = p.get("merge") or {}
        ref = merge.get("commit") if finish_landed(p) else None
        when = datetime.fromisoformat(at.replace("Z", "+00:00")).timestamp()
        ref = ref or next(sha for sha, ct in history if ct <= when)
        own = [w for w in merge.get("undeclared_writes") or [] if f"{stem}_ADDENDUM" in w]
        out["read"] += 1
        try:
            late = D.addenda_not_given(repo, events, {**p, "merge": {**merge, "addenda_written": own}}, ref)
        except Exception as exc:                                    # noqa: BLE001 - reported as a row
            out["errors"].append([stem, at, f"{type(exc).__name__}: {str(exc)[:160]}"])
            continue
        out["named"] += [dict(repo=name, stem=stem, file=Path(x).name, finish=at, outcome=p.get("outcome"),
                              own=";".join(Path(o).name for o in own)) for x in late]
    for n in out["named"]:
        n["last"] = n["finish"] == out["last_finish"][n["stem"]][0]
    return out


def main() -> None:
    root, opened = sys.argv[1:3]
    t = time.monotonic()
    with ProcessPoolExecutor(5) as pool:
        got = list(pool.map(replay, [root] * len(REPOS), REPOS))
    named = [n for g in got for n in g["named"]]
    with open(HERE / "named.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["repo", "stem", "file", "finish", "outcome", "last", "own"], lineterminator="\n")
        w.writeheader()
        w.writerows(named)
    for g in got:
        print(f"{g['repo']}: {g['finishes']} finishes, {g['read']} of tasks with an addendum, "
              f"{len(g['named'])} named, {len(g['errors'])} unreadable")
        for x in g["errors"]:
            print("   unreadable", x)
    at_last = {(n["repo"], n["file"]) for n in named if n["last"]}
    anywhere = {(n["repo"], n["file"]) for n in named}
    late = [r for r in csv.DictReader(open(opened)) if r["after_last_launch"] == "True"]
    ends = {g["repo"]: g["last_finish"] for g in got}
    print(f"\nFAC-546's {len(late)} late addenda with a log:")
    for r in late:
        k = (r["repo"], r["file"])
        added = D.git(Path(root) / r["repo"], "log", "-1", "--diff-filter=A", "--format=%cI", "main", "--",
                      f"cc_tasks/{r['file']}").stdout.strip()
        how = "at the last finish" if k in at_last else "at an earlier finish" if k in anywhere else "NOT NAMED"
        print(f"  {how:21} {r['returned']:6} {r['repo']} {r['stem'][11:40]} A{r['n']} filed {added} "
              f"last finish {ends[r['repo']].get(r['stem'])}")
    known = {(r["repo"], r["file"]) for r in late}
    print("\nNamed at a task's last finish and not among them:")
    for n in named:
        if n["last"] and (n["repo"], n["file"]) not in known:
            print(f"  {n['repo']} {n['file'][11:60]} {n['finish']} {n['outcome']}")
    print(f"\nnamed at some finish: {len(anywhere)} addenda; at the task's last finish: {len(at_last)}; "
          f"{time.monotonic() - t:.0f} s")


if __name__ == "__main__":
    main()
