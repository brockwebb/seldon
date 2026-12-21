"""SEL-271 (answers factory filing 62d97b3a): a task made terminal by another hand after its finish's state read and
before its fast-forward does not merge.

`cc_tasks/2026-12-21_SEL-271_filing_62d97b3a_is_answered_a_task_made_terminal_before_its_fast_forward_does_not_merge.md`.
Reading: `docs/evidence/terminal_before_fast_forward/reading.md`.

SEL-041 was superseded on the operator's word while the dispatcher's merge gate ran (factory DIAG-032, sections 2 and
6), and did not land only because that gate timed out. The finish reads the task's state once (`finish_session`),
then the merge round gates for minutes and fast-forwards with no read of its own task: a time-of-check to time-of-use
race (CWE-367). The fixture moves the task to a terminal state inside the round's own gate, the window SEL-041's
supersession fell in, and asks that main does not move, the branch and worktree are kept, and the finish record
names the state it saw.
"""
from __future__ import annotations

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.config import load_project_config
from seldon.core import dispatch as D
from seldon.core import finish_rule as FR
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub
from seldon.commands.dispatch import dispatch_group


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _finished(p, stem) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
            and e["payload"].get("source_file") == f"cc_tasks/{stem}.md"]


def _state(driver, aid) -> str:
    with driver.session(database=NEO4J_DB) as s:
        return s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.state AS s", id=aid).single()["s"]


def _kept_branch(tmp_path, driver, dc):
    """A finished session's kept branch, its task back `in_progress`, ready for the merge round: what the finish
    hands `_merge` once its state read saw `in_progress` (the session exits 1 so the first finish keeps the tree)."""
    p = make_project(tmp_path)          # the scaffold declares `gate_command: true`
    add_task(p, "a")
    tid = register(p, driver, dc, "a", "2026-12-21T00:00:01Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "worktree_name": "a", "exit": 1}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    kept = _finished(p, "a")[-1]
    assert kept["outcome"] == "session_failed", kept
    S.transition_task(project_dir=p, driver=driver, database=NEO4J_DB, domain_config=dc, artifact_id=tid,
                      current_state="blocked", new_state="in_progress", actor=S.ACTOR, authority="accepted")
    finish = {**kept, "graph_state_observed": "in_progress"}
    extra = {"stem": "a", "branch": kept["branch"], "source_file": kept["source_file"],
             "worktree": kept["worktree"], "linked": kept.get("linked") or []}
    return p, tid, finish, extra


def _end_during_gate(monkeypatch, p, driver, dc, tid, to_state):
    """His word lands while the round's gate runs: the task moves to `to_state` by `desktop`, then the gate returns."""
    real = W._gate
    seen = []

    def gate(*a, **kw):
        out = real(*a, **kw)
        if to_state is not None:
            S.transition_task(project_dir=p, driver=driver, database=NEO4J_DB, domain_config=dc, artifact_id=tid,
                              current_state="in_progress", new_state=to_state, actor="desktop",
                              authority="accepted", terminal_reason="on his word, while the merge gate ran")
        seen.append(kw.get("call_site"))
        return out
    monkeypatch.setattr(W, "_gate", gate)
    return seen


def _landed(p, branch) -> bool:
    """The branch's work is on main: its tip is an ancestor of main, or its file is there. Main's sha alone says
    nothing: the round commits the journals and its own records to main whether or not the branch lands."""
    tip = git(p, "rev-parse", branch).stdout.strip()
    ancestor = git(p, "merge-base", "--is-ancestor", tip, "main", check=False).returncode == 0
    return ancestor or git(p, "cat-file", "-e", "main:out/a.txt", check=False).returncode == 0


def _merge(p, driver, dc, finish, extra):
    config = load_project_config(p)
    W._merge(p, config, driver, NEO4J_DB, dc, None, D.load_dispatch_config(p, config), finish, "a", extra)


# `rejected` has no edge from `in_progress` in the ResearchTask machine (research.yaml), so it cannot arise here.
@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("to_state", ["withdrawn", "superseded"])
def test_a_task_ended_while_its_merge_gate_runs_is_not_merged(tmp_path, neo4j_driver, dc, monkeypatch, to_state):
    p, tid, finish, extra = _kept_branch(tmp_path, neo4j_driver, dc)
    seen = _end_during_gate(monkeypatch, p, neo4j_driver, dc, tid, to_state)
    _merge(p, neo4j_driver, dc, finish, extra)
    assert seen == ["merge_gate"], seen
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == FR.SESSION_FAILED and fin["ok"] is False, fin
    assert fin["task_terminal"] == to_state and fin["graph_state_observed"] == to_state, fin
    assert fin["merge"]["reason"] == W.TASK_TERMINAL_BEFORE_FAST_FORWARD and fin["merge"]["task_state"] == to_state
    assert not _landed(p, extra["branch"]), "the branch's work reached main"
    assert (p / extra["worktree"]).is_dir(), "the worktree is kept"
    assert git(p, "rev-parse", "--verify", "-q", extra["branch"], check=False).returncode == 0, "the branch is kept"
    kept = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_WORKTREE_KEPT
            and e["payload"]["task_id"] == tid]
    assert kept[-1]["outcome"] == FR.SESSION_FAILED, kept
    assert _state(neo4j_driver, tid) == to_state, "his word stands; the dispatcher does not move the task"


@pytest.mark.usefixtures("neo4j_available")
def test_a_task_still_in_progress_at_the_fast_forward_merges_as_before(tmp_path, neo4j_driver, dc, monkeypatch):
    p, tid, finish, extra = _kept_branch(tmp_path, neo4j_driver, dc)
    _end_during_gate(monkeypatch, p, neo4j_driver, dc, tid, None)
    _merge(p, neo4j_driver, dc, finish, extra)
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "merged", fin
    assert _landed(p, extra["branch"])
    assert _state(neo4j_driver, tid) == "completed"


@pytest.mark.usefixtures("neo4j_available")
def test_a_state_that_cannot_be_read_at_the_fast_forward_does_not_merge(tmp_path, neo4j_driver, dc, monkeypatch):
    """Fail closed: a round that cannot read its own task's state does not land it; it is blocked
    `database_unavailable`, the reason the automatic redrive answers (AD-038-R2), as the finish's own read is."""
    p, tid, finish, extra = _kept_branch(tmp_path, neo4j_driver, dc)
    real_gate, real_state = W._gate, S._state_of
    down = []

    def gate(*a, **kw):
        out = real_gate(*a, **kw)
        down.append(True)
        return out

    def state_of(driver, database, task_id):
        if down and task_id == tid:
            down.clear()
            raise S.DATABASE_UNAVAILABLE[1]("the graph went away")
        return real_state(driver, database, task_id)
    monkeypatch.setattr(W, "_gate", gate)
    monkeypatch.setattr(S, "_state_of", state_of)
    _merge(p, neo4j_driver, dc, finish, extra)
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "database_unavailable" and fin["ok"] is False, fin
    assert fin["merge"]["reason"] == W.TASK_TERMINAL_BEFORE_FAST_FORWARD and "the graph went away" in \
        fin["database_error"], fin
    assert not _landed(p, extra["branch"]), "the branch's work reached main"
    assert _state(neo4j_driver, tid) == "blocked"
