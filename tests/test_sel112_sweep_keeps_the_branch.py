"""SEL-112: the sweep removes a finished task's worktree and keeps its branch, whatever main's history.

`cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md`
and its ADDENDUM 01; AD-034 ADDENDUM 26 (AD-034-R54), amending AD-034 ADDENDUM 02 (DISP-002 Part B).

The worktree directory and the branch are two things. `git worktree remove` loses no commit while the branch ref is
kept, so the directory's test is that no tracked file is modified (and that the tree's HEAD is on its branch); the
branch's test is ancestry, which `git branch -d` applies. Before this, both sweeps put the branch test in front of the
directory, and factory's FAC-122R measured 56 of 58 finished trees (about 37 GB) kept forever by it.

Every case is planted in a temporary git repository: worktrees cut with `git worktree add`, the dispatcher's records
appended to the project's event store, and the graph's task states read from a table (`_state_of` patched), since the
sweeps read nothing else from the graph.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core.events import append_event, make_event, read_events
from tests.dispatch_scaffold import git, make_project


def _wt(p: Path, name: str, *, commit: bool = False, ignored: bool = True) -> tuple:
    """Cut `.claude/worktrees/<name>` on `worktree-<name>` from main; optionally one commit beyond main and one
    gitignored file inside. Returns `(rel, branch)`."""
    rel, branch = f".claude/worktrees/{name}", f"worktree-{name}"
    git(p, "worktree", "add", "-q", rel, "-b", branch, "main")
    wt = p / rel
    if commit:
        (wt / f"{name}.txt").write_text(f"{name}\n", encoding="utf-8")
        git(wt, "add", f"{name}.txt")
        git(wt, "commit", "-q", "-m", f"work {name}", "--", f"{name}.txt")
    if ignored:
        (wt / "logs").mkdir(exist_ok=True)
        (wt / "logs" / "debris.log").write_text("x\n", encoding="utf-8")
    return rel, branch


def _tip(p: Path, branch: str) -> str | None:
    r = git(p, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False)
    return r.stdout.strip() if r.returncode == 0 else None


def _merged(p: Path, task_id: str, rel: str, branch: str, **extra) -> None:
    append_event(p, make_event(D.EVENT_FINISHED, "dispatcher", "accepted",
                               {"task_id": task_id, "outcome": "merged", "ok": True, "worktree": rel,
                                "branch": branch, **extra}))


def _kept(p: Path, task_id: str, rel: str, branch: str) -> None:
    append_event(p, make_event(D.EVENT_WORKTREE_KEPT, "dispatcher", "accepted",
                               {"task_id": task_id, "worktree": rel, "branch": branch,
                                "outcome": "session_failed", "reason": "session_failed"}))


@pytest.fixture
def states(monkeypatch):
    table: dict = {}
    monkeypatch.setattr(S, "_state_of", lambda driver, database, task_id: table.get(task_id))
    return table


def _removed(p: Path) -> dict:
    return {e["payload"]["worktree"]: e["payload"] for e in read_events(p)
            if e["event_type"] == D.EVENT_WORKTREE_REMOVED}


# --------------------------------------------------------------------------------------- trees that go, branch kept

def test_a_merged_task_whose_branch_main_does_not_contain_loses_its_tree_and_keeps_its_branch(tmp_path):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "rebased", commit=True)
    tip = _tip(p, branch)
    (p / rel / "notes.txt").write_text("untracked\n", encoding="utf-8")
    _merged(p, "t-rebased", rel, branch)
    assert git(p, "merge-base", "--is-ancestor", branch, "main", check=False).returncode != 0

    swept = W.sweep(p)
    assert [r["worktree"] for r in swept] == [rel]
    assert not (p / rel).exists()
    assert _tip(p, branch) == tip, "the branch is the record of the work; it is never deleted here"
    rec = _removed(p)[rel]
    assert rec["branch_kept"] is True and rec["branch_in_main"] is False
    assert rec["discarded_ignored"] == ["logs/"] and rec["discarded_untracked"] == ["notes.txt"]


def test_a_pass_landed_merge_r30_is_swept_like_any_merged_record(tmp_path):
    """ADDENDUM 01 amendment 2: an R30 landing writes `merged` with `finished_by: "pass"`."""
    p = make_project(tmp_path)
    rel, branch = _wt(p, "landed", commit=True)
    tip = _tip(p, branch)
    _merged(p, "t-landed", rel, branch, finished_by="pass")
    assert [r["worktree"] for r in W.sweep(p)] == [rel]
    assert not (p / rel).exists() and _tip(p, branch) == tip
    assert _removed(p)[rel]["branch_kept"] is True


@pytest.mark.parametrize("state", ["completed", "superseded", "withdrawn"])
def test_an_ended_tasks_kept_tree_with_commits_beyond_main_goes_and_its_branch_stays(tmp_path, states, state):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "ended", commit=True)
    tip = _tip(p, branch)
    (p / rel / "scratch.txt").write_text("untracked\n", encoding="utf-8")
    _kept(p, "t-ended", rel, branch)
    states["t-ended"] = state

    swept = W.sweep_stale_kept(p, None, "db")
    assert [r["worktree"] for r in swept] == [rel]
    assert not (p / rel).exists()
    assert _tip(p, branch) == tip, "git branch -d refused it, and nothing deletes it with -D"
    rec = _removed(p)[rel]
    assert rec["branch_kept"] is True and rec["branch_delete_error"], rec
    assert rec["task_state"] == state and rec["reason"] == "stale_kept"
    assert rec["discarded_ignored"] == ["logs/"] and rec["discarded_untracked"] == ["scratch.txt"]


def test_an_ended_tasks_tree_whose_branch_main_contains_has_its_branch_deleted_with_d(tmp_path, states):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "empty")
    _kept(p, "t-empty", rel, branch)
    states["t-empty"] = "superseded"
    swept = W.sweep_stale_kept(p, None, "db")
    assert [r["worktree"] for r in swept] == [rel]
    assert not (p / rel).exists() and _tip(p, branch) is None
    assert _removed(p)[rel]["branch_kept"] is False


def test_a_redriven_tasks_empty_tree_goes_with_its_branch_as_before(tmp_path, states):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "redriven")
    _kept(p, "t-redriven", rel, branch)
    states["t-redriven"] = "accepted"
    assert [r["worktree"] for r in W.sweep_stale_kept(p, None, "db")] == [rel]
    assert _tip(p, branch) is None


# --------------------------------------------------------------------------------------------- trees that stay

def test_a_modified_tracked_file_keeps_the_tree_in_both_sweeps(tmp_path, states):
    p = make_project(tmp_path)
    m_rel, m_branch = _wt(p, "mdirty", commit=True)
    k_rel, k_branch = _wt(p, "kdirty", commit=True)
    (p / m_rel / "mdirty.txt").write_text("changed\n", encoding="utf-8")
    (p / k_rel / "kdirty.txt").write_text("changed\n", encoding="utf-8")
    _merged(p, "t-m", m_rel, m_branch)
    _kept(p, "t-k", k_rel, k_branch)
    states["t-k"] = "completed"
    assert W.sweep(p) == [] and W.sweep_stale_kept(p, None, "db") == []
    assert (p / m_rel).is_dir() and (p / k_rel).is_dir() and not _removed(p)


@pytest.mark.parametrize("state", ["in_progress", "blocked"])
def test_an_open_tasks_tree_stays(tmp_path, states, state):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "open")
    _kept(p, "t-open", rel, branch)
    states["t-open"] = state
    assert W.sweep_stale_kept(p, None, "db") == []
    assert (p / rel).is_dir() and _tip(p, branch)


@pytest.mark.parametrize("state", ["proposed", "accepted"])
def test_a_redriven_tasks_tree_keeps_todays_rules(tmp_path, states, state):
    """An untracked file, or a commit beyond main, keeps a redriven task's tree: it will run again."""
    p = make_project(tmp_path)
    u_rel, u_branch = _wt(p, "untracked")
    c_rel, c_branch = _wt(p, "ahead", commit=True)
    (p / u_rel / "left.txt").write_text("x\n", encoding="utf-8")
    _kept(p, "t-u", u_rel, u_branch)
    _kept(p, "t-c", c_rel, c_branch)
    states.update({"t-u": state, "t-c": state})
    assert W.sweep_stale_kept(p, None, "db") == []
    assert (p / u_rel).is_dir() and (p / c_rel).is_dir()


def test_a_tree_no_dispatcher_record_names_is_never_touched(tmp_path, states):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "operators", commit=True)
    assert W.sweep(p) == [] and W.sweep_stale_kept(p, None, "db") == []
    assert (p / rel).is_dir() and _tip(p, branch)


def test_a_tree_whose_head_left_its_branch_stays(tmp_path, states):
    """Removing a tree whose HEAD carries commits its branch does not would lose them: the branch must hold HEAD."""
    p = make_project(tmp_path)
    rel, branch = _wt(p, "detached", commit=True)
    wt = p / rel
    git(wt, "checkout", "-q", "--detach")
    (wt / "more.txt").write_text("more\n", encoding="utf-8")
    git(wt, "add", "more.txt")
    git(wt, "commit", "-q", "-m", "detached work", "--", "more.txt")
    _merged(p, "t-detached", rel, branch)
    assert W.sweep(p) == []
    assert wt.is_dir()


def _lease(p: Path, stem: str, body: dict) -> Path:
    cfg = D.load_dispatch_config(p)
    path = D.worktree_lease_path(p, cfg, stem)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


def test_a_tree_a_live_lease_names_stays(tmp_path, states):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "leased", commit=True)
    _merged(p, "t-leased", rel, branch)
    _kept(p, "t-leased2", *_wt(p, "leased2", commit=True))
    states["t-leased2"] = "completed"
    # A holder before `supervising` is judged by its PID (worktree_holder_alive): another live process.
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        _lease(p, "leased", {"holder": "x", "pid": proc.pid, "worktree": rel, "branch": branch})
        _lease(p, "leased2", {"holder": "x", "pid": proc.pid, "worktree": ".claude/worktrees/leased2"})
        assert W.sweep(p) == [] and W.sweep_stale_kept(p, None, "db") == []
        assert (p / rel).is_dir() and (p / ".claude/worktrees/leased2").is_dir()
    finally:
        proc.kill()
        proc.wait()


def test_a_tree_a_live_process_group_names_stays(tmp_path, states):
    """A released lease whose recorded session group still runs (a session outliving its supervisor)."""
    p = make_project(tmp_path)
    rel, branch = _wt(p, "pg", commit=True)
    _merged(p, "t-pg", rel, branch)
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
    try:
        _lease(p, "pg", {"holder": None, "worktree": rel, W.SESSION_PGID_FIELD: proc.pid})
        assert W.sweep(p) == []
        assert (p / rel).is_dir()
    finally:
        proc.kill()
        proc.wait()
    assert [r["worktree"] for r in W.sweep(p)] == [rel], "once the group is gone the tree goes"


def test_the_callers_own_lease_does_not_hold_its_tree(tmp_path, states):
    """The sweep after a merge runs in the supervisor that holds the merged task's lease (`sweep_after_merge` from
    `_finish_merged`), after its session ended and its `session_pgid` was dropped. That holder is the caller, so its
    lease does not keep the tree: `test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge` caught the
    tree kept when it did."""
    p = make_project(tmp_path)
    rel, branch = _wt(p, "own", commit=True)
    _merged(p, "t-own", rel, branch)
    _lease(p, "own", {"holder": "x", "pid": os.getpid(), "supervising": False, "worktree": rel, "branch": branch})
    assert [r["worktree"] for r in W.sweep(p)] == [rel]


def test_a_dead_lease_does_not_hold_a_tree(tmp_path, states):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "deadlease", commit=True)
    _merged(p, "t-dl", rel, branch)
    _lease(p, "deadlease", {"holder": None, "worktree": rel})
    assert [r["worktree"] for r in W.sweep(p)] == [rel]


# ------------------------------------------------------------------------------------------------------ dry run

def test_dry_run_reports_what_each_sweep_would_remove_and_removes_nothing(tmp_path, states):
    p = make_project(tmp_path)
    m_rel, m_branch = _wt(p, "drym", commit=True)
    k_rel, k_branch = _wt(p, "dryk", commit=True)
    _merged(p, "t-dm", m_rel, m_branch)
    _kept(p, "t-dk", k_rel, k_branch)
    states["t-dk"] = "withdrawn"
    before = len(read_events(p))

    m = W.sweep(p, dry_run=True)
    k = W.sweep_stale_kept(p, None, "db", dry_run=True)
    assert [r["worktree"] for r in m] == [m_rel] and [r["worktree"] for r in k] == [k_rel]
    assert all(r["dry_run"] is True for r in m + k)
    assert k[0]["branch_kept"] is True, "a dry run says -d would refuse a branch main does not contain"
    assert (p / m_rel).is_dir() and (p / k_rel).is_dir()
    assert _tip(p, m_branch) and _tip(p, k_branch)
    assert len(read_events(p)) == before, "a dry run writes no record"
