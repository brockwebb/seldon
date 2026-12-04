"""`edge_writes_met`: whether the two tasks of a `precedes` edge measurably wrote the same paths (SEL-097, AD-034-R48).

AD-034-R48 rules that the successor's merge records, for each edge of the merged task, whether the two tasks'
measured write sets met. It is R48's audit: SEL-093 found that 141 of 263 measured edges (54%) had endpoints that
wrote a common path, and that nothing recorded which edges were reads-its-output and which order only
(AD-034 ADDENDUM 22 section 1 item 8). With a kind on every new edge, this record says whether a `writes` edge's two
tasks did write alike, and how often a `reads` or `order` edge's did.

**What a write set is.** As SEL-093 measured it (``scripts/sel093_write_sets.py``), and nothing predicted:

* the merging task: the non-union paths its own commits changed, which the merge round already holds (``writes``);
* the other task, when it merged: ``old..new`` of the fast-forward its merge round made, read from the dispatch
  branch's reflog (the line whose new value is its finish's ``merge.commit``);
* the other task, when it was blocked with its branch kept: the branch's changes since its fork with its launch base;
* anything else (never launched, still running, a branch since deleted, a reflog line expired): unmeasured, and the
  row says why with ``met: null``. The audit counts only measured rows, as SEL-093 did with its unmeasured
  endpoints.

`merge=union` paths are left out on both sides: git merges them by union and AD-034-R7 checks them, so two tasks
appending to one ledger have not met (ADDENDUM 22 section 1 item 3).

Both endpoints merge, so an edge is recorded twice: at the first merge the other side is usually unmeasured, at the
second it is measured. The audit reads the measured rows.
"""
from __future__ import annotations

from pathlib import Path

from seldon.core import worktree as WT
from seldon.core.stations import finish_landed
from seldon.core.precedence import REL_TYPE_UPPER, edge_kind

#: The merge record's key (AD-034-R48).
RECORD_KEY = "edge_writes_met"

#: How the other endpoint's write set was read. The first two are SEL-093's exact sources.
SOURCE_FAST_FORWARD = "reflog_fast_forward"
SOURCE_KEPT_BRANCH = "kept_branch_diff"
SOURCE_UNMEASURED = "unmeasured"


def task_edges(driver, database: str, task_id: str) -> list:
    """Every `precedes` edge with `task_id` at either end: `{from_id, to_id, kind, other_id, other_source_file}`.

    Bound to `:Artifact` at both ends for the reason :func:`seldon.core.precedence.read_edges` gives. `kind` is how
    the edge reads (an edge with none reads `order`).
    """
    q = (f"MATCH (a:Artifact)-[r:{REL_TYPE_UPPER}]->(b:Artifact) "
         "WHERE a.artifact_id = $id OR b.artifact_id = $id "
         "RETURN a.artifact_id AS from_id, b.artifact_id AS to_id, r.kind AS kind, "
         "       a.source_file AS from_src, b.source_file AS to_src "
         "ORDER BY from_id, to_id")
    with driver.session(database=database) as s:
        rows = s.run(q, id=task_id).data()
    out = []
    for r in rows:
        mine_is_from = r["from_id"] == task_id
        out.append({"from_id": r["from_id"], "to_id": r["to_id"], "kind": edge_kind(r["kind"]),
                    "other_id": r["to_id"] if mine_is_from else r["from_id"],
                    "other_source_file": r["to_src"] if mine_is_from else r["from_src"]})
    return out


def latest_finish(events: list, task_id: str) -> dict | None:
    """The payload of the task's last `dispatch_finished`, or None when it never finished a launch."""
    last = None
    for e in events:
        if e.get("event_type") == "dispatch_finished" and (e.get("payload") or {}).get("task_id") == task_id:
            last = e["payload"]
    return last


def fast_forward_base(project_dir: Path, branch: str, commit: str) -> str | None:
    """The value `branch` held before the fast-forward that moved it to `commit`, from its reflog; None if absent.

    The reflog is read as git writes it (`<old> <new> <who> <when>\\t<message>`), at the path git names for it, so a
    linked worktree reads the primary's log. Only a move that ends at `commit` is taken; the last one wins, as a
    commit can be reached only once by a fast-forward.
    """
    r = WT.git(project_dir, "rev-parse", "--git-path", f"logs/refs/heads/{branch}")
    if r.returncode != 0:
        return None
    path = Path(r.stdout.strip())
    path = path if path.is_absolute() else project_dir / path
    if not path.is_file():
        return None
    old = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        head = line.partition("\t")[0].split()
        if len(head) >= 2 and head[1] == commit and head[0] != commit:
            old = head[0]
    return old


def measured_writes(project_dir: Path, branch: str, events: list, task_id: str) -> dict:
    """The other endpoint's measured write set: `{paths, source, why}`; `paths` None when unmeasured."""
    fin = latest_finish(events, task_id)
    if fin is None:
        return {"paths": None, "source": SOURCE_UNMEASURED, "why": "no dispatch_finished"}
    merge = fin.get("merge") or {}
    # SEL-135 (REVIEW-012 F-01): every landed finish, `parts_not_in_merge` included, is measured by its fast-forward.
    if finish_landed(fin) and merge.get("commit"):
        old = fast_forward_base(project_dir, branch, merge["commit"])
        if old is None:
            return {"paths": None, "source": SOURCE_UNMEASURED,
                    "why": f"no reflog line of {branch} moves it to {merge['commit'][:12]}"}
        r = WT.git(project_dir, "diff", "--name-only", "--no-renames", old, merge["commit"])
        if r.returncode != 0:
            return {"paths": None, "source": SOURCE_UNMEASURED, "why": (r.stderr or r.stdout).strip()[-300:]}
        return {"paths": sorted(p for p in r.stdout.splitlines() if p), "source": SOURCE_FAST_FORWARD, "why": None}
    kept, base = fin.get("branch"), fin.get("base")
    if kept and base and WT.git(project_dir, "rev-parse", "--verify", "-q", f"refs/heads/{kept}").returncode == 0:
        fork = WT.git(project_dir, "merge-base", base, f"refs/heads/{kept}").stdout.strip()
        if fork:
            return {"paths": WT.changed_files(project_dir, fork, f"refs/heads/{kept}"),
                    "source": SOURCE_KEPT_BRANCH, "why": None}
    return {"paths": None, "source": SOURCE_UNMEASURED,
            "why": f"finished {fin.get('outcome')!r} with no merge commit and no kept branch"}


def edge_rows(project_dir: Path, branch: str, events: list, edges: list) -> list:
    """Each edge with the other endpoint's measurement, before the merge's own write set is known."""
    return [{**e, "other": measured_writes(project_dir, branch, events, e["other_id"])} for e in edges]


def non_union(paths, union_of) -> set:
    """`paths` less the ones git merges by union: the write set both this audit and the kept branch's hold compare
    (SEL-098 ADDENDUM 01 section 2: one filter, so the hold and `edge_writes_met` cannot disagree about a branch)."""
    paths = list(paths or [])
    return set(paths) - set(union_of(paths))


def met(rows: list, own_writes: list, union_of) -> list:
    """The records: one per edge, `met` True/False on measured rows and None on unmeasured ones.

    Args:
        rows: :func:`edge_rows`' output.
        own_writes: The merging task's write set, union paths included (the merge round's ``writes``).
        union_of: ``paths -> the subset git merges by union`` (:func:`seldon.core.worktree.union_files` in the
            merged tree), applied to both sides.
    """
    own = non_union(own_writes, union_of)
    out = []
    for r in rows:
        other = r["other"]
        rec = {"from_id": r["from_id"], "to_id": r["to_id"], "kind": r["kind"], "other_source": other["source"]}
        if other["paths"] is None:
            rec.update({"met": None, "why": other["why"]})
        else:
            theirs = non_union(other["paths"], union_of)
            common = sorted(own & theirs)
            rec.update({"met": bool(common), "common": common})
        out.append(rec)
    return out
