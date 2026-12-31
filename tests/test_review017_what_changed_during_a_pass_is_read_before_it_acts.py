"""REVIEW-017 Part B: a pass acted on what it had read before its gates ran, and three ways a session was left spending.

* F-01: a task withdrawn (or blocked, or superseded) while a pass's gate ran was claimed and launched all the same,
  because the claim wrote the state it had read before the gate (`_claim`).
* F-02: the same for a kept branch: a task withdrawn while the regate ran its checks was put back in progress and merged.
* F-03: a stop file placed while a pass's gate ran did not stop the launch that followed (AD-038-R57).
* F-04: a `_run` that raised with its session alive (`on_spawn`, `on_init`) left the session running, inspected by nobody.
* F-05: above one lane, a dead in-place holder's claim and session were never ended (AD-037-R30, REVIEW-016 F-04).

SEL-273 and SEL-276 moved every gate a pass runs out of the filing lock, so a person can now write during it. The
stand-in for that person is a step of that window, wrapped to make their one act after the step's own work.
"""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from tests.dispatch_scaffold import NEO4J_DB, add_task, git, make_project, register, run_cli, write_stub
from tests.test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone import _payloads, _state, dc  # noqa: F401
from tests.test_no_gate_runs_under_the_filing_lock import MODES, Case, _unpassed
from tests.test_review016_the_operators_word_and_a_lost_holders_session import _died_leaving_its_session, _ended


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    from seldon.core import qc
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


def _run_as(p: Path, mode: str) -> None:
    if MODES[mode]:
        path = p / "seldon.yaml"
        conf = yaml.safe_load(path.read_text(encoding="utf-8"))
        conf["dispatch"].update(MODES[mode])
        path.write_text(yaml.safe_dump(conf), encoding="utf-8")
        git(p, "commit", "-q", "-am", f"run as {mode}")


def _during(monkeypatch, module, step: str, act) -> None:
    """`act()` once, just after the pass's own `step` has done its work."""
    real, done = getattr(module, step), []

    def wrapped(*a, **k):
        out = real(*a, **k)
        if not done:
            done.append(True)
            act()
        return out
    monkeypatch.setattr(module, step, wrapped)


def _withdraw(p, driver, dc, tid, state):  # noqa: F811
    S.transition_task(project_dir=p, driver=driver, database=NEO4J_DB, domain_config=dc, artifact_id=tid,
                      current_state=state, new_state="withdrawn", actor="human", authority="accepted",
                      session_id=None, terminal_reason="the operator took it back")


def _one_task(tmp_path, driver, dc, mode):  # noqa: F811
    p = make_project(tmp_path)
    add_task(p, "r17")
    tid = register(p, driver, dc, "r17", "2026-12-23T00:00:00Z")
    write_stub(p, {"r17": {"write": {"out/r17.txt": "x\n"}}})
    _run_as(p, mode)
    return p, tid


# ======================================================================================== F-01: the claim

@pytest.mark.parametrize("mode", ["serial", "parallel"])
@pytest.mark.usefixtures("neo4j_available")
def test_a_task_withdrawn_while_the_pass_gated_is_not_launched(tmp_path, neo4j_driver, dc, monkeypatch, mode):  # noqa: F811
    p, tid = _one_task(tmp_path, neo4j_driver, dc, mode)
    _during(monkeypatch, S, "_main_red_regate", lambda: _withdraw(p, neo4j_driver, dc, tid, "proposed"))
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert _payloads(p, D.EVENT_LAUNCHED, tid) == [], "the pass launched work the operator had withdrawn"
    assert _state(neo4j_driver, tid) == "withdrawn", res.output
    (refused,) = _payloads(p, D.EVENT_REFUSED, tid)
    assert refused["reason"] == "claim_failed" and "withdrawn" in refused["error"], refused


# ======================================================================================== F-02: the regate

@pytest.mark.usefixtures("neo4j_available")
def test_kept_work_withdrawn_while_its_checks_ran_is_not_merged(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    c = Case(tmp_path, neo4j_driver, dc, "r17_regate")
    _unpassed(c, monkeypatch, "serial")
    _during(monkeypatch, W, "run_task_checks", lambda: _withdraw(c.p, neo4j_driver, dc, c.tid, "blocked"))
    n = len(c.finishes())
    res = run_cli(c.p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert _payloads(c.p, W.EVENT_REGATED, c.tid)[-1]["outcome"] == "pass", "the plant: its checks passed"
    assert git(c.p, "show", "main:out/work.txt", check=False).returncode != 0, "withdrawn work was merged"
    assert _state(neo4j_driver, c.tid) == "withdrawn" and len(c.finishes()) == n, res.output


# ======================================================================================== F-03: the stop file

@pytest.mark.parametrize("mode", ["serial", "parallel"])
@pytest.mark.usefixtures("neo4j_available")
def test_a_stop_file_placed_while_the_pass_gated_stops_the_launch(tmp_path, neo4j_driver, dc, monkeypatch, mode):  # noqa: F811
    p, tid = _one_task(tmp_path, neo4j_driver, dc, mode)
    stop = D.config_path(p, D.load_dispatch_config(p)["stop_file"])

    def place():
        stop.parent.mkdir(parents=True, exist_ok=True)
        stop.write_text("", encoding="utf-8")
    _during(monkeypatch, S, "_main_red_regate", place)
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert _payloads(p, D.EVENT_LAUNCHED, tid) == [], "the pass launched past the operator's stop file"
    assert _state(neo4j_driver, tid) == "proposed" and str(stop) in res.output, res.output


# ======================================================================================== F-04: a wait that raises

#: A session: says its worktree as the CLI does, then works for five minutes.
SESSION = ("import json, sys, time; print(json.dumps({'type': 'system', 'subtype': 'init', 'cwd': sys.argv[1], "
           "'session_id': 's'}), flush=True); time.sleep(300)")


@pytest.mark.parametrize("own_group", [True, False], ids=["inspected", "uninspected"])
@pytest.mark.parametrize("where", ["on_spawn", "on_init"])
def test_a_session_whose_holder_fails_after_the_spawn_is_ended(tmp_path, monkeypatch, where, own_group):
    p = make_project(tmp_path)
    child = f"child-r17-{uuid.uuid4()}"     # its own: a stop ends every process on the machine that carries it (SEL-387)
    spawned = []
    real = S.subprocess.Popen

    def popen(*a, **k):
        spawned.append(real(*a, **k))
        return spawned[-1]
    monkeypatch.setattr(S.subprocess, "Popen", popen)

    def full(*_):
        raise OSError(28, "No space left on device")
    try:
        with pytest.raises(OSError, match="No space left"):
            S._run([sys.executable, "-c", SESSION, str(p)], p, tmp_path / "s.log", child,
                   inspector=(lambda: {}) if own_group else None, inspect_every_s=1.0, **{where: full})
        assert _ended(spawned[-1]), "the session still runs, and no process waits on it"
    finally:
        for proc in spawned:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


# ======================================================================================== F-05: above one lane

@pytest.mark.usefixtures("neo4j_available")
def test_above_one_lane_a_dead_in_place_holders_session_is_ended_and_its_task_blocked(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p, tid, proc = _died_leaving_its_session(tmp_path, neo4j_driver, dc, monkeypatch, "r17_left")
    _run_as(p, "parallel")
    try:
        res = run_cli(p, dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
        assert _state(neo4j_driver, tid) == "blocked", res.output
        assert _ended(proc), "the session still runs, with nothing inspecting it"
        (fin,) = _payloads(p, D.EVENT_FINISHED, tid)
        assert fin["outcome"] == "holder_gone" and fin["orphaned_session_terminated"] is True, fin
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
