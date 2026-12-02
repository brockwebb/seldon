"""SEL-070 Part A: the dispatcher's stations and the lane (REVIEW-002 F-02, F-03, F-05, F-06, F-07, F-10).

`cc_tasks/2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say.md`;
rulings AD-038 ADDENDUM 20 (R27 and R40 amended) and AD-034 ADDENDUM 17 (R26, R38 and R41 amended).

* F-03: c13 releases a refusal only when every premise it recorded was recorded `false` (it ran and failed) and is a
  launch premise now; an unrunnable launch premise is held on its Issue, and one Issue is filed per premise episode.
* F-02: a launch-premise wait ends at `dispatch.stations.premise_wait_timeout_s` (Airflow's sensor default, seven
  days), counted from the later of the wait's first record and the date the premise names; it then becomes a false
  premise with its Issue. A check that timed out gave no reading, so it is unrunnable, not a wait.
* F-05: lane tasks are bounded by the lane's `slots`, not by each other's declaration; `slots: 2` runs two.
* F-06: a scheduled checkout the scheduled run did not create is recorded once per episode and joins the stuck streak.
* F-07: R41 holds only a task the dispatcher launched; a person's block of a task never launched is not held.
* F-10: a project may declare `dispatch.evidential_checks`; then only a matching check is merge evidence. Without it a
  check is evidence unless it cannot fail (a constant command, `|| true`, or a reading of the task's own RESULT).
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_stations as ST
from seldon.commands import dispatch_worktree as W
from seldon.core import completion_gate as CG
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import lane as LN
from seldon.core import stations as Q
from seldon.core.events import make_event, read_events
from tests.dispatch_scaffold import NEO4J_DB, add_task, make_project, register, run_cli, write_stub

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def dc():
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML
    return load_domain_config(RESEARCH_YAML)


def _issues(driver, stem: str) -> int:
    with driver.session(database=NEO4J_DB) as s:
        return s.run("MATCH (i:Issue) WHERE i.name = $n RETURN count(i) AS n", n=f"premise_false: {stem}").single()["n"]


def _refusals(p: Path, reason: str) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_REFUSED
            and (e.get("payload") or {}).get("reason") == reason]


# ================================================================== F-03: an unrunnable launch premise is held

def test_part_a_an_unrunnable_launch_premise_is_not_read_as_a_wait():
    premises = [{"kind": "check", "at": "launch", "line": 3, "statement": "the tool runs", "command": "/no/tool"}]
    row = {"line": 3, "statement": "the tool runs", "kind": "check", "command": "/no/tool"}
    assert Q.is_wait_premise(premises, {**row, "outcome": "false"})
    assert not Q.is_wait_premise(premises, {**row, "outcome": "unrunnable"})
    assert not Q.is_wait_premise(premises, {**row, "outcome": Q.WAIT_EXPIRED})


def test_part_a_c13_holds_an_unrunnable_launch_premise_on_its_open_issue():
    premises = [{"kind": "check", "at": "launch", "line": 3, "statement": "the tool runs", "command": "/no/tool"}]
    ev = make_event(D.EVENT_REFUSED, "dispatcher", "accepted",
                    {"task_id": "t1", "reason": Q.REFUSED_PREMISE_FALSE, "issue_id": "i1", "source_file": "cc_tasks/u.md",
                     "false": [{"line": 3, "statement": "the tool runs", "kind": "check", "command": "/no/tool",
                                "outcome": "unrunnable"}]})
    assert "t1" in ST.premise_holds([ev], lambda _i: "open", lambda _rel: premises)


@neo4j_tests
def test_part_a_an_unrunnable_launch_premise_over_three_passes_files_one_issue(tmp_path, neo4j_driver, dc):
    """REVIEW-002 F-03 as reported: before, c13 released it each pass and station (a) filed a fresh Issue."""
    p = make_project(tmp_path)
    add_task(p, "u", "**Parts:** A 1.0.\n**Premises:**\n- premise: the tool runs | check: /no/such/sel070/tool "
                     "| at: launch\n")
    register(p, neo4j_driver, dc, "u", "2026-11-29T00:00:00Z")
    write_stub(p, {"u": {"write": {"out/u.txt": "u\n"}}})
    for _ in range(3):
        res = run_cli(p, S.dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
    assert _issues(neo4j_driver, "u") == 1
    assert len(_refusals(p, Q.REFUSED_PREMISE_FALSE)) == 1
    assert not [e for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]


# ================================================================== F-02: a wait ends at its timeout

def test_part_a_a_timed_out_check_is_unrunnable_not_a_wait(tmp_path):
    text = "**Premises:**\n- premise: x | check: sleep 9 | at: launch\n"
    review = Q.review_premises(tmp_path, text, dict(Q.STATIONS_DEFAULTS),
                               run=lambda *_a, **_k: {"outcome": "fail", "exit": None, "timed_out": True,
                                                      "tail": "timed out after 1s"})
    assert not review.get("waiting") and review["false"][0]["outcome"] == "unrunnable"


def test_part_a_the_real_runner_marks_a_timeout(tmp_path):
    r = Q.run_check("sleep 5", tmp_path, 0.2)
    assert r["outcome"] == "fail" and r.get("timed_out") is True


def test_part_a_the_wait_timeout_is_a_station_key_with_airflows_default():
    assert Q.STATIONS_DEFAULTS["premise_wait_timeout_s"] == 7 * 24 * 3600
    with pytest.raises(Q.StationsConfigError, match="premise_wait_timeout_s"):
        Q.load_stations_config({"stations": {"premise_wait_timeout_s": 0}})


def test_part_a_a_wait_expires_from_the_later_of_its_start_and_its_date():
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    week = 7 * 24 * 3600
    assert Q.premise_wait_expired("2026-12-01T00:00:00Z", None, week, now)
    assert not Q.premise_wait_expired("2026-12-05T00:00:00Z", None, week, now)
    # It names 2026-12-05: the wait is expected until then, and the timeout counts from that date.
    assert not Q.premise_wait_expired("2026-11-20T00:00:00Z", "2026-12-05", week, now)
    assert Q.premise_wait_expired("2026-11-20T00:00:00Z", "2026-12-02", week, now)
    assert not Q.premise_wait_expired(None, None, week, now)


@neo4j_tests
def test_part_a_a_wait_past_its_timeout_becomes_a_false_premise_with_one_issue(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path, dispatch_extra={"stations": {"premise_wait_timeout_s": 1}})
    add_task(p, "w", "**Parts:** A 1.0.\n**Premises:**\n- premise: the export exists | check: test -f "
                     ".seldon/never_written | at: launch\n")
    register(p, neo4j_driver, dc, "w", "2026-11-29T00:00:00Z")
    write_stub(p, {"w": {"write": {"out/w.txt": "w\n"}}})
    assert run_cli(p, S.dispatch_group, ["once"]).exit_code == 0
    assert len(_refusals(p, Q.REFUSED_PREMISE_WAITING)) == 1 and _issues(neo4j_driver, "w") == 0
    time.sleep(1.5)
    for _ in range(2):
        res = run_cli(p, S.dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
    (false,) = _refusals(p, Q.REFUSED_PREMISE_FALSE)
    assert false["false"][0]["outcome"] == Q.WAIT_EXPIRED, false
    assert _issues(neo4j_driver, "w") == 1
    assert not [e for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]


# ================================================================== F-05: lane slots act

LANE_CFG = {"name_pattern": "^OODA-", "slots": 2, "writes": ["cc_tasks/**"], "merge_wait_s": 60}


def _conc(paths, exclusive=False):
    return {"exclusive": exclusive, "paths": list(paths), "resources": []}


def _lane_row(tid):
    return {"task_id": tid, "concurrency": _conc([]), "lane": True}


def test_part_a_two_lane_slots_run_two_lane_tasks():
    lane = LN.load_lane(LANE_CFG)
    plan = D.plan_launches([_lane_row("L2")], [_lane_row("L1")], 3, {}, lane=lane)
    assert plan["launch"] == ["L2"], plan
    plan = D.plan_launches([_lane_row("L1"), _lane_row("L2"), _lane_row("L3")], [], 3, {}, lane=lane)
    assert plan["launch"] == ["L1", "L2"] and plan["deferred"]["L3"]["reason"] == LN.DEFERRED_LANE_SLOTS, plan


def test_part_a_one_lane_slot_still_runs_one_and_the_writes_still_hold_others():
    lane = LN.load_lane({**LANE_CFG, "slots": 1})
    plan = D.plan_launches([_lane_row("L2")], [_lane_row("L1")], 3, {}, lane=lane)
    assert plan["launch"] == [] and plan["deferred"]["L2"]["reason"] == LN.DEFERRED_LANE_SLOTS
    plan = D.plan_launches([{"task_id": "b", "concurrency": _conc(["cc_tasks/x.md"]), "lane": False}],
                           [_lane_row("L1")], 3, {}, lane=LN.load_lane(LANE_CFG))
    assert plan["deferred"]["b"]["reason"] == "overlap"


# ================================================================== F-06: an unowned scheduled checkout rings

def test_part_a_an_unowned_scheduled_checkout_is_recorded_once_and_rings_the_streak(tmp_path, monkeypatch):
    p = make_project(tmp_path)
    cfg = D.load_dispatch_config(p)
    monkeypatch.setattr(GP, "declared", lambda g: True)
    monkeypatch.setattr(GP, "scheduled_due", lambda events, g, idle: "due: test")

    def refused(*a, **k):
        raise GP.GateConfigError("dispatch.gate.scheduled_worktree names /x, which exists and which the scheduled "
                                 "run did not create")
    monkeypatch.setattr(GATE, "run_scheduled", refused)
    threshold = D.stuck_threshold(cfg, GATE.REFUSED_SCHEDULED_CHECKOUT)
    for _ in range(threshold + 1):
        assert GATE.maybe_run(p, cfg, idle=True, session_id="s") is None
    errors = [e for e in read_events(p) if e["event_type"] == GATE.EVENT_SCHEDULED_ERROR]
    assert len(errors) == 1 and errors[0]["payload"]["refused"] is True, errors
    stuck = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_STUCK]
    assert [s["criterion"] for s in stuck] == [GATE.REFUSED_SCHEDULED_CHECKOUT], stuck
    monkeypatch.setattr(GATE, "run_scheduled", lambda *a, **k: {"ok": True})
    GATE.maybe_run(p, cfg, idle=True, session_id="s")
    assert D.standing_key(GATE.REFUSED_SCHEDULED_CHECKOUT) not in D.read_stuck_state(p, cfg)


# ================================================================== F-07: R41 reads the dispatcher's blocks only

def _state(aid, to):
    return make_event("artifact_state_changed", "human", "accepted", {"artifact_id": aid, "to_state": to})


def _launch(aid):
    return make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted", {"task_id": aid})


def test_part_a_r41_does_not_hold_a_task_a_person_blocked_that_was_never_launched():
    assert not CG.r41_held([_state("t", "blocked")], "t", "blocked")
    assert not CG.r41_held([_state("t", "blocked"), _state("t", "in_progress")], "t", "in_progress")


def test_part_a_r41_still_holds_a_launched_task_blocked_after_its_launch():
    assert CG.r41_held([_launch("t"), _state("t", "blocked")], "t", "blocked")
    assert CG.r41_held([_launch("t"), _state("t", "blocked"), _state("t", "in_progress")], "t", "in_progress")
    assert not CG.r41_held([_state("t", "blocked"), _launch("t")], "t", "in_progress")


# ================================================================== F-10: what a stop-gate check proves

OWN = "cc_tasks/2026-11-29_x.md"


@pytest.mark.parametrize("command", [
    "true", ":", "echo ok", "printf done", "exit 0", "ls cc_tasks/2026-11-29_x_RESULT.md",
    # SEL-072 (REVIEW-003 F-01): the runner executes argv with no shell, so `&&` and `||` are list operators only
    # inside `sh -c`; `tests/test_sel072_part_a.py` runs the unwrapped forms through `run_check`.
    "cat cc_tasks/2026-11-29_x_RESULT.md", "sh -c 'test -f cc_tasks/2026-11-29_x_RESULT.md && true'",
    "sh -c 'python -m pytest tests/ || true'", "test -f ./cc_tasks/2026-11-29_x_RESULT.md",
])
def test_part_a_a_check_that_cannot_fail_is_no_evidence(command):
    assert not W.evidential_check(command), command


# SEL-076 (REVIEW-004 F-01, AD-034 ADDENDUM 21): the default is no longer "any check that can fail" but an allow-list
# (`dispatch.evidence_commands`, default `pytest`). A check that can fail and runs no test of the tree (a grep, a
# presence test) is now no evidence; the merge then needs a gate record or runs the project's gate.
@pytest.mark.parametrize("command,evidential", [
    ("python -m pytest tests/ -q -k x", True), ("grep -q needle seldon/core/x.py", False),
    ("test -f docs/other.md", False),
    ("test -f cc_tasks/2026-11-29_x_RESULT.md && grep -q 'Recall used' cc_tasks/2026-11-29_x_RESULT.md", False),
])
def test_part_a_a_check_that_can_fail_is_evidence_by_default(command, evidential):
    assert W.evidential_check(command) is evidential, command


def test_part_a_declared_evidential_patterns_invert_the_default():
    templates = D.load_evidence_commands(["pytest", "seldon verify"])
    assert W.evidential_check("python -m pytest tests/ -q", templates)
    assert W.evidential_check("env PYTHONPATH=. seldon verify", templates)
    assert not W.evidential_check("grep -q needle seldon/core/x.py", templates)
    # SEL-072 (REVIEW-003 F-01): with no shell, `||` and `true` are pytest's file arguments and the check fails; only
    # inside `sh -c` is `|| true` the constant tail.
    assert not W.evidential_check("sh -c 'python -m pytest tests/ || true'", templates)


def test_part_a_evidential_checks_is_validated_at_load(tmp_path):
    # SEL-076: the regular-expression key is retired and refused; its successor is validated at load.
    p = make_project(tmp_path, dispatch_extra={"evidential_checks": [r"\bpytest\b"]})
    with pytest.raises(D.DispatchConfigError, match="evidential_checks"):
        D.load_dispatch_config(p)
    q = make_project(tmp_path / "ok", dispatch_extra={"evidence_commands": ["pytest"]})
    assert D.load_dispatch_config(q)["evidence_commands"] == (("pytest",),)


def test_part_a_the_finish_counts_only_declared_evidence(tmp_path):
    p = make_project(tmp_path)
    from seldon.core.events import append_event
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": "t", "child_session_id": "c", "source_file": OWN}))
    append_event(p, make_event(Q.EVENT_STOP_GATE, "dispatcher", "accepted",
                               {"child_session_id": "c", "verdict": "pass", "failed": [],
                                # SEL-072 (REVIEW-003 F-02): only a check that passed is counted.
                                "parts": [{"part": "A", "checks": [{"command": "grep -q x y.py", "outcome": "pass"},
                                                                   {"command": "python -m pytest tests/",
                                                                    "outcome": "pass"}]}]}))
    # SEL-076: the default allow-list (`pytest`) already excludes the grep.
    assert S._gate_reading(p, "t", "c")["checks_evidential"] == 1
    assert S._gate_reading(p, "t", "c", (("pytest",),))["checks_evidential"] == 1
    assert S._gate_reading(p, "t", "c", (("seldon", "gate", "run"),))["checks_evidential"] == 0
