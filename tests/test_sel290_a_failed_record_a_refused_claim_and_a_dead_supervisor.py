"""SEL-290 (REVIEW-018 F-02 to F-04): a step that only keeps a record, or comes before the last refusal, is not the act.

* F-02: an inspection whose own error record could not be written raised out of `_run`'s wait, and `_run` then ended
  the healthy session it was waiting on.
* F-03: the usage-limit hold's one trial was claimed, and the pass recorded `launched`, before the claim, which can
  still refuse. Nothing launched and every repository on the machine waited another interval (AD-038-R56).
* F-04: a parallel or lane supervisor that died left no `dispatch_worktree_named` and no `worktree_kept`, so neither
  sweep read its tree, and its scratch folder stayed with it (AD-034-R68).
"""
from __future__ import annotations

import os
import signal
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_lane as LANE_CMD
from seldon.commands import dispatch_stations as ST
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.config import load_project_config
from seldon.core import artifacts as A
from seldon.core import dispatch as D
from seldon.core import usage_limit as UL
from seldon.core.events import StoreLockTimeout
from tests.dispatch_scaffold import NEO4J_DB, add_task, make_project, register, run_cli, write_stub
from tests.test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone import _payloads, _state, dc  # noqa: F401
from tests.test_a_tasks_scratch_goes_when_its_task_ends import (  # noqa: F401  (home and states are fixtures)
    _event, _launch, _records, _sweeps, _wt, home, states)
from tests.test_a_usage_limit_hold_is_tried_and_retired import EVERY, _stale_record
from tests.test_an_order_written_during_a_pass_is_kept import _held_lines, _launched, _once, _order, _project
from tests.test_dispatch_parallel import NONEXCL, _leases, _wait
from tests.test_no_gate_runs_under_the_filing_lock import LANE, PARALLEL
from tests.test_review017_what_changed_during_a_pass_is_read_before_it_acts import (  # noqa: F401
    _during, _env, _withdraw)
from tests.test_sel097_writes_edge_dispatch import _wait_settled

MODES = ["serial", "parallel"]
graph = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _extra(mode: str) -> dict:
    return {**PARALLEL, "max_parallel": 2} if mode == "parallel" else {}


# =================================================================================== F-02: a record that cannot be kept

#: A session that works until the file it is given exists, then ends well.
SESSION = ("import pathlib, sys, time\nend = time.monotonic() + 60\n"
           "while not pathlib.Path(sys.argv[1]).exists():\n"
           "    time.sleep(0.05)\n"
           "    if time.monotonic() > end: sys.exit(9)\n")


def _child() -> str:
    """A session id of the test's own: a reap stops every process that carries the id, another gate worker's too."""
    return f"child-290-{uuid.uuid4()}"


def _locked_out(*_a, **_k):
    raise StoreLockTimeout("the event store is locked")


def _failing(p, monkeypatch, which: str):
    """Each of the three callbacks that write a record inside the wait, with the store refusing every write."""
    cfg = D.load_dispatch_config(p)
    monkeypatch.setattr(ST, "_emit", _locked_out)
    monkeypatch.setattr(ST, "inspect_in_flight", _locked_out)
    if which == "holder":
        return ST.holder_inspector(p, cfg, "t")
    if which == "supervisor":
        return W.recorded_inspector(ST.holder_inspector(p, cfg, "t"), p, "t", "child")
    monkeypatch.setattr(LANE_CMD, "launch_beside", _locked_out)
    monkeypatch.setattr(S, "_emit", _locked_out)
    return LANE_CMD.beside(lambda: {}, p, {}, None, None, None, None, cfg, None, "t")


def _run_beside(p, tmp_path, inspector):
    """`_run` on the stand-in session, which ends once the inspector has been called three times."""
    go, calls = tmp_path / "go", []

    def tick():
        calls.append(True)
        if len(calls) == 3:
            go.write_text("", encoding="utf-8")
        return inspector()
    log = tmp_path / "s.log"
    code = S._run([sys.executable, "-c", SESSION, str(go)], p, log, _child(), inspector=tick, inspect_every_s=0.2)
    return code, log.read_text(encoding="utf-8"), calls


@pytest.mark.parametrize("which", ["holder", "supervisor", "lane"])
def test_a_session_outlives_an_inspection_that_cannot_be_recorded(tmp_path, monkeypatch, capsys, which):
    p = make_project(tmp_path)
    code, log, calls = _run_beside(p, tmp_path, _failing(p, monkeypatch, which))
    assert code == 0 and log.rstrip().endswith("EXIT=0"), log
    assert len(calls) >= 3, "the next tick inspects again"
    assert "StoreLockTimeout" in capsys.readouterr().err


def test_a_session_outlives_an_inspection_whose_failure_cannot_even_be_said(tmp_path, monkeypatch):
    """A full disk: the supervisor's stderr is a file on it."""
    p = make_project(tmp_path)

    def full(*_a, **_k):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(S.click, "echo", full)
    code, log, _ = _run_beside(p, tmp_path, full)
    assert code == 0 and "EXIT=0" in log


@pytest.mark.parametrize("recorded", [True, False], ids=["recorded", "record_fails"])
def test_a_reap_a_later_tick_returns_still_ends_the_session(tmp_path, recorded):
    p, ticks, reaps = make_project(tmp_path), [], []

    def inspector():
        ticks.append(True)
        if len(ticks) == 1:
            _locked_out()
        return {"reap": {"reason": "a hard stop"}}

    def on_reap(reap, pid, sig):
        reaps.append(sig)
        if not recorded:
            _locked_out()
    log = tmp_path / "s.log"
    code = S._run([sys.executable, "-c", SESSION, str(tmp_path / "never")], p, log, _child(), inspector=inspector,
                  inspect_every_s=0.2, on_reap=on_reap)
    assert code == -signal.SIGTERM and reaps == ["SIGTERM"] and len(ticks) == 2
    assert f"EXIT={code}" in log.read_text(encoding="utf-8"), "the finish reads how the session ended"


# =============================================================================== F-03: the trial of a claim that refused

def _due(path) -> bool:
    """Would the next repository to ask find the trial due? Read as its gate reads, claiming nothing."""
    return UL.hold(path, project="/x/next", every_s=EVERY, claim=False)["trial"]


def _outcome(p) -> str:
    return D.read_last_pass(p, D.load_dispatch_config(p))["outcome"]


def _place_stop(p):
    stop = D.config_path(p, D.load_dispatch_config(p)["stop_file"])
    stop.parent.mkdir(parents=True, exist_ok=True)
    stop.write_text("", encoding="utf-8")


def _by_hand(p, driver, dc, name="by hand"):  # noqa: F811
    """A task no pass launches (it has no file): what a new order puts first so that nothing else can launch."""
    return A.create_artifact(project_dir=p, driver=driver, database=NEO4J_DB, domain_config=dc,
                             artifact_type="ResearchTask", properties={"name": name, "description": name},
                             actor="desktop", authority="accepted")


@graph
@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("limit", [True, False], ids=["limit", "no_limit"])
def test_a_claim_a_stop_file_refuses_spends_no_trial_and_is_no_launch(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch, mode, limit):  # noqa: F811
    p, (a,) = _project(tmp_path, neo4j_driver, dc, ["a"], _extra(mode))
    path = _stale_record(2 * EVERY) if limit else None
    _during(monkeypatch, S, "_usage_limit_claimed", lambda: _place_stop(p))
    out = _once(p)
    assert _launched(p) == [] and _state(neo4j_driver, a) == "proposed", out
    assert _outcome(p) == "nothing_launched", out
    assert path is None or _due(path), "a claim that launched nothing used the machine's trial"


@graph
@pytest.mark.parametrize("mode", MODES)
def test_a_claim_that_raises_gives_the_trial_back(tmp_path, neo4j_driver, dc, monkeypatch, mode):  # noqa: F811
    p, _ids = _project(tmp_path, neo4j_driver, dc, ["a"], _extra(mode))
    path = _stale_record(2 * EVERY)
    monkeypatch.setattr(S, "_claim_refusal", _locked_out)
    with pytest.raises(StoreLockTimeout):               # REVIEW-018 F-08: the fault leaves the pass, as before
        run_cli(p, dispatch_group, ["once"])
    assert _launched(p) == [] and _due(path)


@graph
@pytest.mark.parametrize("mode", MODES)
def test_a_trial_held_by_a_new_order_is_due_again_when_the_pass_launches_nothing(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch, mode):  # noqa: F811
    p, (a,) = _project(tmp_path, neo4j_driver, dc, ["a"], _extra(mode))
    path, b = _stale_record(2 * EVERY), _by_hand(p, neo4j_driver, dc)
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, b, a))
    out = _once(p)
    assert _launched(p) == [] and len(_held_lines(out, a)) == 1, out
    assert _outcome(p) == "nothing_eligible" and _due(path), out


@graph
@pytest.mark.parametrize("mode", MODES)
def test_the_task_put_first_is_launched_as_the_trial(tmp_path, neo4j_driver, dc, monkeypatch, mode):  # noqa: F811
    """SEL-295's rule with a limit in force: the later round asks again, claims again, and its launch is the trial."""
    p, (a, b) = _project(tmp_path, neo4j_driver, dc, ["a", "b"], _extra(mode))
    _stale_record(2 * EVERY)
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, b, a))
    out = _once(p)
    assert _launched(p) == [b] and _payloads(p, D.EVENT_REFUSED, a) == [], out
    assert _outcome(p) == "launched", out
    (lift,) = _payloads(p, UL.EVENT_LIFTED)
    assert lift["task_id"] == b and lift["trials"] == 1, "one trial, bound to the launch that was made"


@graph
def test_a_pass_that_launched_in_an_earlier_round_says_so(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p, (a, b) = _project(tmp_path, neo4j_driver, dc, ["a", "b"], _extra("parallel"), NONEXCL)
    hand = _by_hand(p, neo4j_driver, dc)
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, hand, a))
    out = _once(p)
    assert _launched(p) == [b] and _outcome(p) == "launched", out
    _wait_settled(p, neo4j_driver, ["b"])


@graph
@pytest.mark.parametrize("why", ["order", "stop"])
def test_the_lanes_look_gives_back_the_trial_of_a_claim_that_refused(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch, why):  # noqa: F811
    p, (lane, build) = _project(tmp_path, neo4j_driver, dc, ["OODA-1", "b"], LANE)
    path = _stale_record(2 * EVERY)
    _during(monkeypatch, S, "_usage_limit_claimed",
            (lambda: _order(p, neo4j_driver, dc, build, lane)) if why == "order" else (lambda: _place_stop(p)))
    monkeypatch.setattr(D, "mark_phase", lambda *a, **k: None)
    lease = type("Lease", (), {"path": p / ".seldon" / "dispatch.lock"})()
    got = LANE_CMD.launch_beside(p, load_project_config(p), neo4j_driver, NEO4J_DB, dc, None,
                                 D.load_dispatch_config(p), lease, "holder")
    assert got["launched"] is None and got["why"] == ("held_by_order" if why == "order" else "nothing_launched")
    assert _launched(p) == [] and _due(path)


@graph
def test_a_build_that_held_the_trial_beside_a_refused_check_in_can_claim_it_again(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    """The check-in's claim is refused, the build beside it takes the trial and is held by a new order, and the build
    put first launches as the trial: three claims of it, one launch."""
    p, (lane, a, b) = _project(tmp_path, neo4j_driver, dc, ["OODA-1", "a", "b"], LANE)
    _stale_record(2 * EVERY)
    _during(monkeypatch, S, "_usage_limit_claimed", lambda: (
        _withdraw(p, neo4j_driver, dc, lane, "proposed"),
        _during(monkeypatch, S, "_usage_limit_claimed", lambda: _order(p, neo4j_driver, dc, b, a))))
    out = _once(p)
    assert _launched(p) == [b] and len(_held_lines(out, a)) == 1, out
    assert _outcome(p) == "launched", out
    (lift,) = _payloads(p, UL.EVENT_LIFTED)
    assert lift["task_id"] == b and lift["trials"] == 1


@graph
def test_a_refused_check_in_with_no_build_beside_it_is_no_launch(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p, (lane,) = _project(tmp_path, neo4j_driver, dc, ["OODA-1"], LANE)
    path = _stale_record(2 * EVERY)
    _during(monkeypatch, S, "_usage_limit_claimed", lambda: _withdraw(p, neo4j_driver, dc, lane, "proposed"))
    out = _once(p)
    assert _launched(p) == [] and _outcome(p) == "nothing_launched" and _due(path), out


@graph
def test_a_launched_check_in_is_a_launch_whatever_becomes_of_the_build(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p, (lane, build) = _project(tmp_path, neo4j_driver, dc, ["OODA-1", "b"], LANE)
    _during(monkeypatch, S, "_build_beside_lane", lambda: _place_stop(p))
    out = _once(p)
    assert _launched(p) == [lane] and _outcome(p) == "launched", out
    _wait_settled(p, neo4j_driver, ["OODA-1"])


T0 = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)


def _claimed(tmp_path, monkeypatch) -> Path:
    """A hold whose earlier trial was at T0, with its next one claimed by this process for /x/seldon."""
    path = tmp_path / UL.RECORD_FILE
    monkeypatch.setattr(UL, "now", lambda: T0)
    UL.remember({"resets_at": "2026-12-31T00:00:00Z", "rate_limit_type": "seven_day"}, {"project": "/x/f"}, path)
    UL._write(path, {**UL.read_record(path), "last_trial_at": UL._stamp(T0)})
    assert UL.hold(path, project="/x/seldon", every_s=EVERY, at=T0 + timedelta(seconds=EVERY))["trial"] is True
    return path


def test_a_trial_given_back_is_due_at_once_and_counts_for_nothing(tmp_path, monkeypatch):
    path = _claimed(tmp_path, monkeypatch)
    assert UL.give_back_trial(path, project="/x/seldon") is True
    rec = UL.read_record(path)
    assert "trial" not in rec and rec["last_trial_at"] == UL._stamp(T0) and not rec.get("trials")
    again = UL.hold(path, project="/x/next", every_s=EVERY, at=T0 + timedelta(seconds=EVERY))
    assert again["trial"] is True


@pytest.mark.parametrize("whose", ["a_bound_session", "another_project", "another_process"])
def test_a_trial_that_is_not_this_processs_open_claim_is_never_given_back(tmp_path, monkeypatch, whose):
    path = _claimed(tmp_path, monkeypatch)
    if whose == "a_bound_session":
        assert UL.bind_trial(path, project="/x/seldon", task_id="t", child_session_id="s1", at=T0)
    if whose == "another_process":
        monkeypatch.setattr(UL.os, "getpid", lambda: -1)
    before = UL.read_record(path)
    assert UL.give_back_trial(path, project="/x/other" if whose == "another_project" else "/x/seldon") is False
    assert UL.read_record(path) == before


# ==================================================================================== F-04: a dead supervisor's worktree

def _killed_supervisor(tmp_path, driver, dc, stem, extra, header):  # noqa: F811
    """A real supervisor, killed alone once its session's `init` named the worktree."""
    p = make_project(tmp_path, dispatch_extra=extra)
    add_task(p, stem, header)
    write_stub(p, {stem: {"sleep": 120}})
    tid = register(p, driver, dc, stem, "2026-12-24T00:00:00Z")
    _once(p)
    _wait(lambda: _leases(p)[stem]["body"].get("worktree"), "the worktree's name in the lease")
    sup = _leases(p)[stem]["body"]["pid"]
    os.kill(sup, signal.SIGKILL)
    os.waitpid(sup, 0)
    assert _payloads(p, W.EVENT_WORKTREE_NAMED, tid) == [], "the plant: the name died with the supervisor"
    (launched,) = _payloads(p, D.EVENT_LAUNCHED, tid)
    return p, tid, Path(launched["scratch"])


@graph
@pytest.mark.parametrize("held", [False, True], ids=["empty", "untracked"])
@pytest.mark.parametrize("kind", ["parallel", "lane"])
def test_a_dead_supervisors_tree_goes_when_its_task_ends_unless_it_holds_something(  # noqa: F811
        tmp_path, neo4j_driver, dc, kind, held):  # noqa: F811
    stem, extra, header = (("a", _extra("parallel"), NONEXCL.format(touches="out/a/")) if kind == "parallel"
                           else ("OODA-1", LANE, ""))
    p, tid, scratch = _killed_supervisor(tmp_path, neo4j_driver, dc, stem, extra, header)
    _once(p)
    (fin,) = _payloads(p, D.EVENT_FINISHED, tid)
    tree = p / fin["worktree"]
    assert fin["outcome"] == "holder_gone" and _state(neo4j_driver, tid) == "blocked"
    assert tree.is_dir() and scratch.is_dir()
    if held:
        (tree / "found.md").write_text("what the session found\n", encoding="utf-8")
    _withdraw(p, neo4j_driver, dc, tid, "blocked")
    out = _once(p)
    assert tree.exists() is held and scratch.exists() is held, out
    (kept,) = _payloads(p, D.EVENT_WORKTREE_KEPT, tid)
    assert kept["outcome"] == "holder_gone" and kept["worktree"] == fin["worktree"]


def _finished_only(p: Path, task: str, child: str, **wt) -> dict:
    """What a release before SEL-290 left: a finish that names the tree, and neither other record."""
    x = _launch(p, task, child)
    x["rel"], x["branch"] = _wt(p, task, **wt)
    _event(p, D.EVENT_FINISHED, task_id=task, child_session_id=child, outcome="holder_gone", ok=False,
           worktree=x["rel"], branch=x["branch"])
    return x


def test_a_tree_only_an_unlanded_finish_names_goes_once_its_task_has_ended(tmp_path, states):  # noqa: F811
    p = make_project(tmp_path)
    x = _finished_only(p, "t-fin", "c-fin")
    for state in ("in_progress", "blocked", "accepted", "proposed", None):
        states["t-fin"] = state
        assert _sweeps(p) == [], state
    states["t-fin"] = "completed"
    assert [r["worktree"] for r in _sweeps(p, dry_run=True) if not r.get("scratch")] == [x["rel"]]
    _sweeps(p)
    assert not (p / x["rel"]).exists() and not x["scratch"].exists()
    [rec] = _records(p, D.EVENT_WORKTREE_REMOVED)
    assert rec["reason"] == "kept_unrecorded"


@pytest.mark.parametrize("recorded", [True, False], ids=["kept_record", "finish_only"])
@pytest.mark.parametrize("holds, why", [("untracked", "untracked: found.md"), ("commit", "1 commit(s) beyond main"),
                                        ("process", "a process works in it")])
def test_a_dead_supervisors_tree_that_holds_something_stays_and_says_so(  # noqa: F811
        tmp_path, states, monkeypatch, capsys, recorded, holds, why):  # noqa: F811
    p = make_project(tmp_path)
    x = _finished_only(p, "t-fin", "c-fin", commit=holds == "commit")
    if recorded:
        _event(p, D.EVENT_WORKTREE_KEPT, task_id="t-fin", worktree=x["rel"], branch=x["branch"],
               outcome="holder_gone", reason="holder_gone")
    if holds == "untracked":
        (p / x["rel"] / "found.md").write_text("found\n", encoding="utf-8")
    if holds == "process":
        monkeypatch.setattr(D, "working_directories", lambda: {str((p / x["rel"]).resolve())})
    states["t-fin"] = "withdrawn"
    assert _sweeps(p) == [] and (p / x["rel"]).is_dir() and x["scratch"].is_dir()
    assert why in capsys.readouterr().err
