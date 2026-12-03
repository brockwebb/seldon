"""SEL-114 Part C (AD-037-R30): a finished task whose supervisor died is landed by the next pass.

FAC-189 and OODA-200, 2026-12-02: each session exited 0 with its RESULT committed and its Stop gate passed, and its
supervisor then died at its own merge (`ImportError: cannot import name 'store_relpath'`). The next pass blocked the
task `released_unfinished` and a person redrove it into a second session (one more session and 77 minutes).

The fixture is that state, made for real: a pass runs the stub session to its end and its merge dies (the merge round
raises, as the supervisor's import did), leaving the task `in_progress`, its branch and worktree kept and every record
of the session in the store. A worktree lease then names a process that is gone, as the dead supervisor's did. The
next pass's stale-holder path (`_reap_stale`) must land it: one `supervisor_lost`, the merge round, a finish
`finished_by: pass`, the task completed. The planted controls (AD-038-R45) each take one condition away and must be
blocked exactly as before; a holder that is alive is left alone.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import stations as QS
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

PARTS = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n- `check: test -f out/work.txt`\n"
#: A pid no process has: the DD-022 liveness rule reads it as gone.
DEAD_PID = 999_999
SUPERVISOR_DEATH = "ImportError: cannot import name 'store_relpath' from 'seldon.core.events'"


class SupervisorDied(Exception):
    """Stands in for the import that killed the supervisor at its merge."""


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _payloads(p, kind):
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _state(neo4j_driver, task_id):
    with neo4j_driver.session(database=NEO4J_DB) as s:
        return s.run("MATCH (t:ResearchTask {artifact_id: $i}) RETURN t.state AS s", i=task_id).single()["s"]


def _died_at_its_merge(tmp_path, neo4j_driver, dc, monkeypatch, stem: str) -> dict:
    """A session that finished green, whose merge never ran: the state a dead supervisor leaves."""
    p = make_project(tmp_path)
    add_task(p, stem, PARTS)
    tid = register(p, neo4j_driver, dc, stem, "2026-12-02T00:00:00Z")
    write_stub(p, {stem: {"write": {"out/work.txt": "work\n"}, "part_complete": ["A"], "stop_hook": True,
                          "exit": 0}})

    def die(*a, **k):
        raise SupervisorDied(SUPERVISOR_DEATH)
    with monkeypatch.context() as m:
        m.setattr(W, "_merge", die)
        with pytest.raises(SupervisorDied):
            run_cli(p, dispatch_group, ["once"])
    assert _state(neo4j_driver, tid) == "in_progress"
    (named,) = [n for n in _payloads(p, W.EVENT_WORKTREE_NAMED) if n["task_id"] == tid]
    assert (p / named["worktree"]).exists()
    gates = [g for g in _payloads(p, QS.EVENT_STOP_GATE) if g["child_session_id"] == named["child_session_id"]]
    assert gates and gates[-1]["verdict"] == "pass", gates
    # The task file's committed state is what a pass reads; the store's lines are committed by the pass's reconcile.
    cfg = D.load_dispatch_config(p)
    log_dir = D.config_path(p, cfg["log_dir"])
    (log_dir / f"{stem}.supervisor.log").write_text(f"Traceback (most recent call last):\n{SUPERVISOR_DEATH}\n",
                                                    encoding="utf-8")
    body = {"holder": D.holder_id(DEAD_PID), "pid": DEAD_PID, "acquired_at": "2026-12-02T22:00:15Z",
            "heartbeat_at": "2026-12-02T22:00:15Z", "task": tid, "worktree_task": tid, "stem": stem,
            "source_file": f"cc_tasks/{stem}.md", "worktree": None, "branch": None, "base": None,
            "child_session_id": named["child_session_id"], "linked": [], "supervising": True}
    lease_path = D.worktree_lease_path(p, cfg, stem)
    lease_path.parent.mkdir(parents=True, exist_ok=True)
    lease_path.write_text(json.dumps(body), encoding="utf-8")
    return {"p": p, "tid": tid, "stem": stem, "named": named, "cfg": cfg, "body": body, "log_dir": log_dir}


def _reap(w, neo4j_driver, dc):
    running = [{"task_id": w["tid"], "name": w["stem"], "stem": w["stem"], "source_file": f"cc_tasks/{w['stem']}.md",
                "lease": D.read_lease(D.worktree_lease_path(w["p"], w["cfg"], w["stem"]))}]
    prev = Path.cwd()
    os.chdir(w["p"])
    try:
        return W._reap_stale(w["p"], neo4j_driver, NEO4J_DB, dc, None, w["cfg"], running)
    finally:
        os.chdir(prev)


def _assert_blocked_as_before(w, neo4j_driver):
    fin = _payloads(w["p"], D.EVENT_FINISHED)[-1]
    assert fin["outcome"] in ("holder_gone", "released_unfinished"), fin
    assert "finished_by" not in fin
    assert _state(neo4j_driver, w["tid"]) == "blocked"
    assert git(w["p"], "merge-base", "--is-ancestor", w["named"]["branch"], "main", check=False).returncode != 0


@pytest.mark.usefixtures("neo4j_available")
def test_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass(tmp_path, neo4j_driver, dc, monkeypatch):
    w = _died_at_its_merge(tmp_path, neo4j_driver, dc, monkeypatch, "sel114_lost_landed")
    assert _reap(w, neo4j_driver, dc) == []
    (lost,) = _payloads(w["p"], W.EVENT_SUPERVISOR_LOST)
    assert lost["task_id"] == w["tid"] and lost["supervisor_log_last_line"] == SUPERVISOR_DEATH
    assert lost["branch"] == w["named"]["branch"], "the branch comes from dispatch_worktree_named, not the lease"
    fin = _payloads(w["p"], D.EVENT_FINISHED)[-1]
    assert fin["outcome"] == "merged" and fin["finished_by"] == "pass", fin
    assert _state(neo4j_driver, w["tid"]) == "completed"
    assert git(w["p"], "show", "main:out/work.txt").stdout == "work\n"


@pytest.mark.usefixtures("neo4j_available")
def test_planted_control_a_session_that_did_not_exit_0_is_blocked(tmp_path, neo4j_driver, dc, monkeypatch):
    w = _died_at_its_merge(tmp_path, neo4j_driver, dc, monkeypatch, "sel114_lost_exit1")
    log = w["log_dir"] / f"{w['stem']}.log"
    log.write_text(log.read_text(encoding="utf-8").replace("\nEXIT=0\n", "\nEXIT=1\n"), encoding="utf-8")
    _reap(w, neo4j_driver, dc)
    _assert_blocked_as_before(w, neo4j_driver)
    assert _payloads(w["p"], W.EVENT_SUPERVISOR_LOST) == []


@pytest.mark.usefixtures("neo4j_available")
def test_planted_control_a_branch_without_a_committed_result_is_blocked(tmp_path, neo4j_driver, dc, monkeypatch):
    w = _died_at_its_merge(tmp_path, neo4j_driver, dc, monkeypatch, "sel114_lost_noresult")
    wt = w["p"] / w["named"]["worktree"]
    git(wt, "rm", "-q", f"cc_tasks/{w['stem']}_RESULT.md")
    git(wt, "commit", "-q", "-m", "the RESULT is gone")
    _reap(w, neo4j_driver, dc)
    _assert_blocked_as_before(w, neo4j_driver)


@pytest.mark.usefixtures("neo4j_available")
def test_planted_control_an_unpassed_stop_gate_is_blocked(tmp_path, neo4j_driver, dc, monkeypatch):
    w = _died_at_its_merge(tmp_path, neo4j_driver, dc, monkeypatch, "sel114_lost_gate")
    append_event(w["p"], make_event(QS.EVENT_STOP_GATE, "dispatcher", "accepted",
                                    {"task_id": w["tid"], "child_session_id": w["named"]["child_session_id"],
                                     "verdict": "block", "failed": ["A: test -f out/work.txt"], "parts": []}))
    _reap(w, neo4j_driver, dc)
    _assert_blocked_as_before(w, neo4j_driver)


@pytest.mark.usefixtures("neo4j_available")
def test_planted_control_a_holder_that_is_alive_is_left_alone(tmp_path, neo4j_driver, dc, monkeypatch):
    w = _died_at_its_merge(tmp_path, neo4j_driver, dc, monkeypatch, "sel114_lost_alive")
    sleeper = subprocess.Popen(["sleep", "60"])
    try:
        lease_path = D.worktree_lease_path(w["p"], w["cfg"], w["stem"])
        lease_path.write_text(json.dumps({**w["body"], "holder": D.holder_id(sleeper.pid), "pid": sleeper.pid,
                                          "supervising": False}), encoding="utf-8")
        live = _reap(w, neo4j_driver, dc)
    finally:
        sleeper.kill()
        sleeper.wait()
    assert [r["task_id"] for r in live] == [w["tid"]]
    assert _payloads(w["p"], W.EVENT_SUPERVISOR_LOST) == []
    assert _state(neo4j_driver, w["tid"]) == "in_progress"


@pytest.mark.usefixtures("neo4j_available")
def test_regate_lands_a_task_blocked_released_unfinished_before_this_landed(tmp_path, neo4j_driver, dc, monkeypatch):
    w = _died_at_its_merge(tmp_path, neo4j_driver, dc, monkeypatch, "sel114_lost_regate")
    with monkeypatch.context() as m:
        # The pass from before SEL-114: it blocks every dead holder.
        m.setattr(W, "lost_landing", lambda *a, **k: {"landable": False, "missing": ["(before SEL-114)"]})
        _reap(w, neo4j_driver, dc)
    _assert_blocked_as_before(w, neo4j_driver)
    res = run_cli(w["p"], dispatch_group, ["regate", w["tid"]])
    assert res.exit_code == 0, res.output
    fin = _payloads(w["p"], D.EVENT_FINISHED)[-1]
    assert fin["outcome"] == "merged" and fin["finished_by"] == "pass", fin
    assert _state(neo4j_driver, w["tid"]) == "completed"
