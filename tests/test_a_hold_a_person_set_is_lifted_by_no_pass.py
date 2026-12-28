"""REVIEW-025 F-01, F-02: a block a person set is lifted by a person, on every path by which a pass lifts a block.

AD-038 ADDENDUM 27 section 3 says how a task is held: `seldon task update <id> --state blocked --reason "..."`, and that the
hold stays until a hand lifts it. Each path below asked only whether the task was `blocked`, so a pass merged or relaunched
it over that word. The first half reads planted records (no Neo4j); the second drives the dispatcher.
"""
from __future__ import annotations

from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.commands.task import task_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import redrive as RD
from seldon.core.events import append_event, make_event, read_events
from tests import test_a_branch_that_repairs_main_is_regated_without_a_green_main as R42
from tests import test_disp003_regate as RG
from tests.dispatch_scaffold import git, make_project, run_cli, task_states
from tests.test_a_redriven_merge_block_goes_on_from_its_kept_branch import (  # noqa: F401
    _flake, _gates, _of, _once, _redrive, blocked, dc)

HOLD = "operator: hold, do not merge"
DISPATCHER = "dispatcher: merge_blocked (exit 0; log logs/a.log)"


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


# ======================================================================================= whose block it is, from the records

def _reason(value, actor="dispatcher") -> dict:
    return make_event("artifact_updated", actor, "accepted", {"artifact_id": "t", "properties": {"block_reason": value}})


def _event(kind, **payload) -> dict:
    return make_event(kind, "dispatcher", "accepted", {"task_id": "t", **payload})


@pytest.mark.parametrize("events,held", [
    ([], None),
    ([_reason(DISPATCHER)], None),
    ([_reason(DISPATCHER), _reason(HOLD, "human")], HOLD),
    ([_reason(DISPATCHER), _reason(HOLD, "desktop"), _event(D.EVENT_FINISHED, outcome="merge_blocked")], HOLD),
    ([_reason(HOLD, "human"), _reason(None, "human")], None),
    ([_reason(HOLD, "human"), _reason(None), _reason(DISPATCHER)], None),
    ([_reason(HOLD, "human"), _event(RD.EVENT_REDRIVE, route="merge")], None),
    ([_event(RD.EVENT_REDRIVE, route="merge"), _reason(HOLD, "human")], HOLD),
], ids=["none", "the_pass", "replaced", "before_the_finish", "left", "blocked_again_by_the_pass", "redriven_since",
        "after_the_redrive"])
def test_a_hold_is_a_reason_a_person_stored_and_no_redrive_has_answered(events, held):
    assert RD.held_by_hand(events, "t") == held
    assert RD.held_by_hand(events, "another") is None


def _planted(tmp_path, outcome, **fields):
    """A project whose task `t` finished `outcome` with its tree kept, and was blocked by the pass."""
    p = make_project(tmp_path)
    (p / "kept").mkdir()
    append_event(p, _event(D.EVENT_FINISHED, outcome=outcome, mode="worktree", worktree="kept", branch="worktree-kept",
                           source_file="cc_tasks/a.md", child_session_id="c", exit_code=0, ok=False, **fields))
    append_event(p, _reason(DISPATCHER))
    return p


@pytest.mark.parametrize("held", [False, True], ids=["the_pass_blocked_it", "a_person_holds_it"])
def test_green_work_the_breaker_blocked_is_not_merged_over_a_hold(tmp_path, monkeypatch, held):
    p, merged = _planted(tmp_path, "classifier_breaker"), []
    if held:
        append_event(p, _reason(HOLD, "human"))
    monkeypatch.setattr(S, "_state_of", lambda *a: "blocked")
    monkeypatch.setattr(W, "is_green", lambda *a: True)
    monkeypatch.setattr(W, "_reopen", lambda *a: True)
    monkeypatch.setattr(W, "merge_extra", lambda *a, **k: {})
    monkeypatch.setattr(W, "_task_name", lambda *a: "a")
    monkeypatch.setattr(W, "_merge", lambda *a, **k: merged.append(a))
    W.remerge_breaker_green(p, {}, None, "db", None, None, {}, run_record=True)
    assert len(merged) == (0 if held else 1)


@pytest.mark.parametrize("held", [False, True], ids=["the_pass_blocked_it", "a_person_holds_it"])
def test_a_dead_supervisors_branch_is_not_landed_over_a_hold(tmp_path, monkeypatch, held):
    p = _planted(tmp_path, W.LOST_OUTCOMES[0])
    if held:
        append_event(p, _reason(HOLD, "human"))
    monkeypatch.setattr(S, "_state_of", lambda *a: "blocked")
    monkeypatch.setattr(D, "worktree_lease_path", lambda *a: p / "no-lease")
    monkeypatch.setattr(D, "read_lease", lambda *a: {})
    monkeypatch.setattr(W, "lost_landing", lambda *a: {})
    assert len(W.lost_candidates(p, None, "db", {}, pending_only=False)) == (0 if held else 1)


@pytest.mark.parametrize("held", [False, True], ids=["the_pass_blocked_it", "a_person_holds_it"])
def test_a_stop_the_pass_redrives_by_itself_is_not_redriven_over_a_hold(tmp_path, monkeypatch, held):
    p = _planted(tmp_path, "failed", failure="database_unavailable")
    if held:
        append_event(p, _reason(HOLD, "human"))
    rows = SimpleNamespace(run=lambda *a, **k: [{"id": "t"}])
    driver = SimpleNamespace(session=lambda **k: nullcontext(rows))
    monkeypatch.setattr(RD, "redrive", lambda *a, **k: {"task_id": "t"})
    monkeypatch.setattr(RD, "lift_satisfied_waits", lambda *a, **k: [])
    assert len(RD.auto_redrive(p, driver, "db", None)) == (0 if held else 1)


# ================================================================================================= the dispatcher, whole

def _task(p, *args) -> None:
    res = run_cli(p, task_group, ["update", _of(p, D.EVENT_FINISHED)[-1]["task_id"], *args])
    assert res.exit_code == 0, res.output


@pytest.mark.parametrize("how", ["the_reason_replaced", "blocked_again"])
def test_a_hold_set_after_a_redrive_stops_the_merge_and_a_new_redrive_asks_for_it_again(blocked, neo4j_driver, how):  # noqa: F811
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    _redrive(p)
    if how == "blocked_again":
        _task(p, "--state", "accepted")
    _task(p, "--state", "blocked", "--reason", HOLD)
    gates = len(_gates(p))
    _once(p)
    assert len(_of(p, D.EVENT_FINISHED)) == 1 and len(_gates(p)) == gates, _of(p, D.EVENT_FINISHED)[-1]["outcome"]
    assert task_states(neo4j_driver)["a"] == "blocked"
    assert git(p, "show", "main:docs/a.md", check=False).returncode != 0, "nothing reached main"
    _redrive(p)
    _once(p)
    assert _of(p, D.EVENT_FINISHED)[-1]["outcome"] == "merged"


@pytest.mark.usefixtures("neo4j_available")
def test_a_repair_of_mains_red_is_not_regated_over_a_hold_and_its_one_regate_is_not_spent(tmp_path, neo4j_driver, dc):  # noqa: F811
    p = R42._project(tmp_path)
    R42._flake(p, True)
    R42._block(p, neo4j_driver, dc, "a", {"state.txt": "ok\n"})
    R42._flake(p, False)
    _task(p, "--state", "blocked", "--reason", HOLD)
    _once(p)
    assert _of(p, GP.EVENT_MAIN_RED_REGATED) == [] and _of(p, D.EVENT_FINISHED)[-1]["outcome"] == "merge_blocked"
    assert task_states(neo4j_driver)["a"] == "blocked"


@pytest.mark.usefixtures("neo4j_available")
def test_kept_work_whose_checks_now_pass_is_not_merged_over_a_hold_unless_a_person_names_it(tmp_path, neo4j_driver, dc):  # noqa: F811
    p = make_project(tmp_path)
    tid, _fin = RG._blocked_session(p, neo4j_driver, dc)
    RG._land_fix_on_main(p)
    _task(p, "--state", "blocked", "--reason", HOLD)
    _once(p)
    assert _of(p, W.EVENT_REGATED) == [] and RG._state(neo4j_driver, tid) == "blocked"
    res = run_cli(p, dispatch_group, ["regate", tid])
    assert res.exit_code == 0 and RG._state(neo4j_driver, tid) == "completed", res.output


@pytest.mark.usefixtures("neo4j_available")
def test_a_hold_set_while_the_checks_run_stops_the_merge(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p = make_project(tmp_path)
    tid, _fin = RG._blocked_session(p, neo4j_driver, dc)
    RG._land_fix_on_main(p)
    checks = W.run_task_checks

    def held_meanwhile(*a, **k):
        _task(p, "--state", "blocked", "--reason", HOLD)
        return checks(*a, **k)
    monkeypatch.setattr(W, "run_task_checks", held_meanwhile)
    _once(p)
    assert _of(p, W.EVENT_REGATED)[-1]["outcome"] == "pass"
    assert _of(p, D.EVENT_FINISHED)[-1]["outcome"] == "stop_gate_unpassed" and RG._state(neo4j_driver, tid) == "blocked"
