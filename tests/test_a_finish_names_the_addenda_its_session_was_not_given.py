"""SEL-287 Part B (answers factory filing 0a2d2765): a finish names the addenda its session was never given.

`dispatch_launched` lists the addenda present at launch (`criteria.c3.addenda`) and nothing compared that list with
main at the finish, so an instruction filed while a session ran left no record of having gone unread. Every
`dispatch_finished` now carries `addenda_not_given`: the paths of the task's addenda on main that the launch did not
give its session. It changes no outcome. An addendum the session wrote itself is not one of them.
"""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import filing as F
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states, write_stub,
)

STEM = "2026-12-23_SEL-900_base_task"
FIELD = "addenda_not_given"


def _addendum(p: Path, n: int, stem: str = STEM, *, tree: Path | None = None, message: str = "") -> str:
    rel = f"cc_tasks/{stem}_ADDENDUM_{n:02d}_x.md"
    at = tree or p
    (at / rel).write_text(f"# ADDENDUM {n:02d}\n\nStep 3 reads the other file.\n", encoding="utf-8")
    git(at, "add", "--", rel)
    git(at, "commit", "-q", "-m", f"addendum {n}{message}", "--", rel)
    return rel


def _launch(p: Path, given=(), child: str = "c-1", task: str = "t-1", **kw) -> None:
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted", {
        "task_id": task, "child_session_id": child, "source_file": f"cc_tasks/{STEM}.md",
        "criteria": {"c3": {"addenda": [Path(g).name for g in given]}}, **kw}))


def _finish(p: Path, child: str | None = "c-1", outcome: str = "session_failed", **kw) -> dict:
    """Written by the one writer every finish goes through."""
    S._emit(p, None, D.EVENT_FINISHED, {"task_id": "t-1", "child_session_id": child, "outcome": outcome,
                                        "source_file": f"cc_tasks/{STEM}.md", "ok": outcome == "merged", **kw})
    return _finishes(p)[-1]


def _finishes(p: Path) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]


# ------------------------------------------------------------------------------------- what a finish carries

@pytest.fixture
def proj(tmp_path) -> Path:
    p = make_project(tmp_path)
    add_task(p, STEM)
    return p


def test_a_finish_with_no_late_addendum_carries_none(proj):
    a1 = _addendum(proj, 1)
    _launch(proj, [a1])
    assert _finish(proj)[FIELD] == []


def test_a_finish_names_each_addendum_the_launch_did_not_list_by_path(proj, capsys):
    a1 = _addendum(proj, 1)
    _launch(proj, [a1], base=git(proj, "rev-parse", "HEAD").stdout.strip())
    a2, a3 = _addendum(proj, 2), _addendum(proj, 3)
    assert _finish(proj, outcome="merged")[FIELD] == [a2, a3]
    assert a2 in capsys.readouterr().err, "said on the pass's own output too"


def test_another_tasks_addendum_is_not_this_ones(proj):
    _launch(proj)
    _addendum(proj, 1, stem="2026-12-23_SEL-901_other")
    assert _finish(proj)[FIELD] == []


def test_the_last_launch_is_the_one_that_counts(proj):
    _launch(proj, child="c-1")
    a1 = _addendum(proj, 1)
    assert _finish(proj, "c-1")[FIELD] == [a1]
    _launch(proj, [a1], child="c-2")
    assert _finish(proj, "c-2", "merged")[FIELD] == [], "the relaunch read it"


def test_an_addendum_filed_between_the_look_and_the_cut_was_in_the_sessions_tree(proj):
    """FAC-482: filed within a minute of launch and read. The launch's list missed it; the tree it cut held it."""
    _launch(proj)
    _addendum(proj, 1)
    append_event(proj, make_event(W.EVENT_WORKTREE_NAMED, "dispatcher", "accepted", {
        "task_id": "t-1", "child_session_id": "c-1", "base": git(proj, "rev-parse", "HEAD").stdout.strip()}))
    a2 = _addendum(proj, 2)
    assert _finish(proj)[FIELD] == [a2]


def test_an_addendum_only_on_the_sessions_branch_is_not_on_main(proj):
    git(proj, "worktree", "add", "-q", ".claude/worktrees/w", "-b", "worktree-w", "main")
    _launch(proj)
    _addendum(proj, 1, tree=proj / ".claude/worktrees/w")
    assert _finish(proj, "c-1", "merge_blocked")[FIELD] == []


def test_an_addendum_the_session_filed_on_main_is_its_own(proj):
    """`cc file` run by the session against the primary: the commit says which session filed it."""
    _launch(proj)
    _addendum(proj, 1, message=f"\n\n{F.FILED_BY_SESSION}: c-1")
    a2 = _addendum(proj, 2, message=f"\n\n{F.FILED_BY_SESSION}: c-coordinator")
    assert _finish(proj)[FIELD] == [a2]


def test_a_finish_whose_launch_is_not_on_record_says_so_and_is_still_written(proj):
    _addendum(proj, 1)
    got = _finish(proj, "c-unknown")
    assert got[FIELD] is None and "dispatch_launched" in got[f"{FIELD}_error"]


def test_a_reading_that_fails_never_stops_the_finish(proj, monkeypatch):
    _launch(proj)
    monkeypatch.setattr(D, "addenda_not_given", lambda *a, **k: (_ for _ in ()).throw(OSError("git is gone")))
    got = _finish(proj)
    assert got["outcome"] == "session_failed"
    assert got[FIELD] is None and "git is gone" in got[f"{FIELD}_error"]


# --------------------------------------------------------------- whole passes, with the stub CLI in place of claude

def _wait(p: Path, n: int, out) -> list:
    deadline = time.monotonic() + 90
    while len(_finishes(p)) < n and time.monotonic() < deadline:
        time.sleep(0.2)
    got = _finishes(p)
    assert len(got) == n, out.output
    return got


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("dispatch_extra", [{}, {"max_parallel": 2}], ids=["serial", "parallel"])
def test_a_green_merge_still_merges_and_names_the_late_addendum_and_not_the_sessions_own(
        tmp_path, neo4j_driver, monkeypatch, dispatch_extra):
    for var in D.API_KEY_VARS:
        monkeypatch.setenv(var, "x")
        monkeypatch.delenv(var)
    p = make_project(tmp_path, real_probe=True, dispatch_extra=dispatch_extra)
    add_task(p, STEM)
    late, own = f"cc_tasks/{STEM}_ADDENDUM_01_late.md", f"cc_tasks/{STEM}_ADDENDUM_02_own.md"
    write_stub(p, {STEM: {"other_commit": {str(p): {late: "# late\n"}}, "write": {own: "# own\n"}}})
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), STEM, "2026-12-23T00:00:01Z")
    out = run_cli(p, dispatch_group, ["once"])
    [done] = _wait(p, 1, out)
    assert done["outcome"] == "merged" and done["ok"] is True, out.output
    assert (p / own).is_file() and (p / late).is_file(), "both are on main"
    assert done[FIELD] == [late]
    assert done["merge"]["addenda_written"] == [own], "the session's own, marked as its own"
    assert task_states(neo4j_driver)[STEM] == "completed"


# ------------------------------------------------------- a resumed session reopens a tree older than the addendum

PLAN = {"worktree": ".claude/worktrees/w", "name": "w", "branch": "worktree-w", "base": "b", "last_commit": "c" * 40,
        "last_subject": "work", "interrupted_at": "t", "evidence": ["transport_error"], "prior_tokens": 5,
        "resumes": 1, "answers": "e"}


def test_a_resumed_session_is_told_of_the_addenda_its_kept_tree_does_not_hold(proj, monkeypatch):
    a1 = _addendum(proj, 1)
    git(proj, "worktree", "add", "-q", PLAN["worktree"], "-b", PLAN["branch"], "main")
    a2 = _addendum(proj, 2)
    monkeypatch.setattr(W.INT, "resume_plan", lambda *a, **k: {**PLAN})
    plan = W.resume_for(proj, "t-1", f"cc_tasks/{STEM}.md")
    assert plan["addenda_not_in_tree"] == [a2]
    said = W.resume_prompt("PROMPT", plan)
    assert f"git show main:{a2}" in said and a1 not in said
    assert git(proj / PLAN["worktree"], "show", f"main:{a2}").stdout.startswith("# ADDENDUM 02"), "it can read it"


def test_a_resume_with_nothing_new_says_what_it_said(proj, monkeypatch):
    git(proj, "worktree", "add", "-q", PLAN["worktree"], "-b", PLAN["branch"], "main")
    monkeypatch.setattr(W.INT, "resume_plan", lambda *a, **k: {**PLAN})
    plan = W.resume_for(proj, "t-1", f"cc_tasks/{STEM}.md")
    assert plan == PLAN
    assert W.resume_prompt("PROMPT", plan) == "PROMPT " + W.INT.resume_clause(PLAN)
