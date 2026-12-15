"""SEL-256 (answering factory filing 22d92b9b): a kept branch whose only difference from main is event-store lines
`kept_events_reconciled` already put on main reads as on main after a cherry-pick.

icsp_notebook ICSP-013's record: the kept commit `3b8bfbf` carried six lines of the tracked `seldon_events.jsonl`;
the dispatcher's `kept_events_reconciled` appended those lines to main (commit `6a1ac08`); the replay cherry-picked the
commit, the store hunk was already on main and dropped out, so main's copy had another patch id, `git cherry main
<branch>` printed `+ 3b8bfbf`, `completion_gate.branch_on_main` returned False and the merge was blocked
`parts_not_in_merge` for Parts the launch had recorded.

Each scenario is a real git repository (the dispatch scaffold's project, store tracked) with the branch's commit, the
reconcile on main and the cherry-pick made by git itself, read by the real `branch_on_main` and `parts_reading`.
SEL-233's own cases (`tests/test_a_part_on_a_cherry_picked_branch_counts_as_landed.py`) are run beside this file.
"""
from __future__ import annotations

import json

from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import kept_events as KE
from seldon.core import stations as QS
from seldon.core.completion_gate import branch_on_main
from seldon.core.events import EVENTS_FILENAME, append_event, make_event
from tests.dispatch_scaffold import add_task, git, make_project

TWO_PARTS = ("**Parts:** A 0.5, B 0.5.\n\n## Part A: the first\n\nAcceptance:\n- `check: test -f out/a.txt`\n\n"
             "## Part B: the second\n\nAcceptance:\n- `check: test -f out/b.txt`\n")
OLD = "worktree-kept"           # the kept launch (ICSP-013's worktree-cheerful-purring-alpaca)
NEW = "worktree-replay"         # the replay that cherry-picked it and merged
STORE = EVENTS_FILENAME


def _line(kind: str, payload: dict, eid: str) -> str:
    e = make_event(kind, "cc", "accepted", payload)
    e["event_id"] = eid
    e["timestamp"] = "2026-12-13T20:00:00Z"
    return json.dumps(e)


def _session_lines(tag: str, n: int = 2) -> list:
    """The kept session's own store lines: what the dispatched session wrote and committed on its branch."""
    return [_line("artifact_state_changed", {"artifact_id": f"{tag}-{i}", "to_state": "in_progress"}, f"{tag}-ev{i}")
            for i in range(n)]


def _append_store(p, lines: list) -> None:
    with (p / STORE).open("a", encoding="utf-8") as fh:
        for raw in lines:
            fh.write(raw + "\n")


def _commit(p, msg: str, *rels: str) -> str:
    git(p, "add", "--", *rels)
    git(p, "commit", "-q", "--no-verify", "-m", msg, "--", *rels)
    return git(p, "rev-parse", "HEAD").stdout.strip()


def _kept_commit(p, store_lines: list, text: str = "a\n") -> str:
    """One commit on OLD writing out/a.txt and appending `store_lines` to the tracked store. Leaves main checked out."""
    git(p, "checkout", "-q", "-b", OLD, "main")
    (p / "out").mkdir(exist_ok=True)
    (p / "out" / "a.txt").write_text(text, encoding="utf-8")
    _append_store(p, store_lines)
    sha = _commit(p, "kept session's work", "out/a.txt", STORE)
    git(p, "checkout", "-q", "main")
    return sha


def _reconcile_on_main(p, lines: list, named: list | None, task_id: str = "t-kept") -> None:
    """What `kept_events_reconciled` does at the keep: append the branch's lines to main's store byte for byte, and a
    record naming them (`named`; None writes no record, the case a line is on main by some other hand)."""
    _append_store(p, lines)
    if named is not None:
        _append_store(p, [_line(KE.EVENT_RECONCILED, {"task_id": task_id, "branch": OLD, "event_ids": named},
                                f"reconcile-{task_id}")])
    _commit(p, "dispatch: reconcile kept events", STORE)


def _advance_main(p) -> None:
    """A commit on main after the branch forked, so the cherry-pick is a new commit, not the branch's own sha."""
    (p / "out").mkdir(exist_ok=True)
    (p / "out" / "main.txt").write_text("main moved\n", encoding="utf-8")
    _commit(p, "main moves on", "out/main.txt")


def _cherry_pick(p, sha: str) -> str:
    git(p, "cherry-pick", sha)
    return git(p, "rev-parse", "HEAD").stdout.strip()


def _ids(lines: list) -> list:
    return [json.loads(raw)["event_id"] for raw in lines]


def _project(tmp_path, stem="sel256"):
    p = make_project(tmp_path)
    add_task(p, stem, TWO_PARTS)
    return p


def _plant(p, tid, stem):
    """The kept launch c1 names OLD and records A; the replay c2 names NEW and records B."""
    src = f"cc_tasks/{stem}.md"

    def emit(kind, payload, ts):
        e = make_event(kind, "dispatcher", "accepted", payload)
        e["timestamp"] = ts
        append_event(p, e)

    emit(D.EVENT_LAUNCHED, {"task_id": tid, "source_file": src, "child_session_id": "c1"}, "2026-12-13T19:00:00Z")
    emit("dispatch_worktree_named", {"task_id": tid, "child_session_id": "c1", "branch": OLD}, "2026-12-13T19:00:01Z")
    emit(QS.EVENT_PART_COMPLETE, {"task_id": tid, "part": "A", "branch": OLD}, "2026-12-13T19:30:00Z")
    emit(D.EVENT_FINISHED, {"task_id": tid, "child_session_id": "c1", "outcome": "session_failed", "branch": OLD},
         "2026-12-13T19:50:00Z")
    emit(D.EVENT_LAUNCHED, {"task_id": tid, "source_file": src, "child_session_id": "c2"}, "2026-12-13T21:00:00Z")
    emit("dispatch_worktree_named", {"task_id": tid, "child_session_id": "c2", "branch": NEW}, "2026-12-13T21:00:01Z")
    emit(QS.EVENT_PART_COMPLETE, {"task_id": tid, "part": "B", "branch": NEW}, "2026-12-13T21:10:00Z")
    return {"task_id": tid, "source_file": src, "child_session_id": "c2", "branch": NEW}


def _icsp013_shape(p, named_from_lines=True):
    """The filing's record: OLD's commit carries out/a.txt and two store lines; the keep reconciles them onto main;
    main moves; the replay cherry-picks OLD's commit, whose store hunk is already on main and drops out."""
    lines = _session_lines("kept")
    sha = _kept_commit(p, lines)
    _reconcile_on_main(p, lines, _ids(lines) if named_from_lines else None)
    _advance_main(p)
    picked = _cherry_pick(p, sha)
    # The fixture's premise, as the filing found it: the copy on main lacks the store hunk, so `git cherry` prints `+`.
    assert git(p, "show", "--name-only", "--format=", picked).stdout.split() == ["out/a.txt"]
    assert git(p, "cherry", "main", OLD).stdout.strip() == f"+ {sha}"
    return sha, lines


def test_a_commit_that_differs_from_its_copy_only_by_reconciled_lines_reads_as_on_main(tmp_path):
    """The filing's case: the only difference is lines a `kept_events_reconciled` record names, already on main."""
    p = _project(tmp_path)
    _icsp013_shape(p)
    on_main, unmerged, why = branch_on_main(p, "main", OLD)
    assert (on_main, unmerged, why) == (True, [], None)


def test_the_kept_launchs_part_counts_at_the_replays_merge(tmp_path):
    """End to end through the merge finish's reader: Part A, recorded by the kept launch, counts as landed."""
    stem = "sel256_parts"
    p = _project(tmp_path, stem)
    _icsp013_shape(p)
    out = W.parts_reading(p, D.load_dispatch_config(p), _plant(p, "t-kept", stem))
    assert out["in_launch"] == ["B"] and out["earlier"] == ["A"] and out["missing"] == [], out


def test_a_commit_whose_copy_differs_by_any_other_line_does_not_read_as_on_main(tmp_path):
    """The copy on main differs in out/a.txt as well as by the reconciled lines: the commit is not on main."""
    p = _project(tmp_path)
    lines = _session_lines("kept")
    sha = _kept_commit(p, lines, text="a\n")
    _reconcile_on_main(p, lines, _ids(lines))
    _advance_main(p)
    (p / "out" / "a.txt").write_text("a, but changed in the copy\n", encoding="utf-8")
    _commit(p, "a different copy", "out/a.txt")
    on_main, unmerged, _why = branch_on_main(p, "main", OLD)
    assert (on_main, unmerged) == (False, [sha])


def test_store_lines_no_reconcile_record_names_do_not_read_as_on_main(tmp_path):
    """The lines are on main byte for byte, but no `kept_events_reconciled` record names them: not loosened."""
    p = _project(tmp_path)
    sha, _lines = _icsp013_shape(p, named_from_lines=False)
    on_main, unmerged, _why = branch_on_main(p, "main", OLD)
    assert (on_main, unmerged) == (False, [sha])


def test_a_store_line_the_record_does_not_name_keeps_the_commit_off_main(tmp_path):
    """Two lines were reconciled, the record names only one: the other is a difference the gate still counts."""
    p = _project(tmp_path)
    lines = _session_lines("kept")
    sha = _kept_commit(p, lines)
    _reconcile_on_main(p, lines, _ids(lines)[:1])
    _advance_main(p)
    _cherry_pick(p, sha)
    on_main, unmerged, _why = branch_on_main(p, "main", OLD)
    assert (on_main, unmerged) == (False, [sha])


def test_a_named_id_whose_line_on_the_branch_differs_from_mains_does_not_read_as_on_main(tmp_path):
    """The record names the id, but the branch's line under it is not the line main holds: not the same change."""
    p = _project(tmp_path)
    lines = _session_lines("kept", n=1)
    altered = [lines[0].replace('"in_progress"', '"blocked"')]
    sha = _kept_commit(p, altered)
    _reconcile_on_main(p, lines, _ids(lines))
    _advance_main(p)
    (p / "out" / "a.txt").write_text("a\n", encoding="utf-8")
    _commit(p, "the copy of out/a.txt", "out/a.txt")
    on_main, unmerged, _why = branch_on_main(p, "main", OLD)
    assert (on_main, unmerged) == (False, [sha])


def test_a_commit_of_only_reconciled_lines_reads_as_on_main(tmp_path):
    """A commit that carried nothing but the session's store lines, all reconciled: all of it is on main."""
    p = _project(tmp_path)
    lines = _session_lines("kept")
    git(p, "checkout", "-q", "-b", OLD, "main")
    _append_store(p, lines)
    _commit(p, "the session's events only", STORE)
    git(p, "checkout", "-q", "main")
    _reconcile_on_main(p, lines, _ids(lines))
    assert git(p, "cherry", "main", OLD).stdout.startswith("+ ")
    assert branch_on_main(p, "main", OLD) == (True, [], None)


def test_a_branch_with_no_store_lines_and_no_copy_is_unchanged(tmp_path):
    """SEL-233's `+` case with a store in the tree: a commit with no patch on main is still not on main."""
    p = _project(tmp_path)
    sha = _kept_commit(p, [])
    on_main, unmerged, _why = branch_on_main(p, "main", OLD)
    assert (on_main, unmerged) == (False, [sha])
