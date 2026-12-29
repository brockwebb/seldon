"""SEL-235 (AD-038 ADDENDUM 27, AD-038-R55): a declared block is lifted by its satisfied waits only when it is for them.

`cc_tasks/2026-12-13_SEL-235_filing_ad57d4de_is_answered_a_declared_block_is_lifted_by_its_satisfie.md`, answering
factory filing `ad57d4de`. AD-038-R9 redrove every declared block on a task whose cross-project waits were satisfied,
without reading the block's stored reason, so four holds a coordinator placed (two on the operator's word) were lifted
by the machine (`docs/evidence/declared_hold_lift/before.md`). A hold and a dependency wait are separate states in the
schedulers this rule resembles (Kubernetes `spec.suspend`, Argo `suspend`, Jira "On Hold"): a finished dependency
never clears a hold.

The fixtures are SEL-008's: a waiting project and a sibling `other` project, each with its own graph.
"""
from __future__ import annotations

import pytest

from seldon.core import cross_project as X
from seldon.core import redrive as RD
from seldon.core.artifacts import transition_task
from tests.test_sel008_cross_project_waits_and_block_reason import (  # noqa: F401  (fixtures)
    OTHER_DB, STORE, _invoke, _lines, _node, _task, domain_config, other, other_db, waiting)
from tests.testdb import TEST_DATABASE

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

#: The four reasons the record shows R9 lifted (`docs/evidence/declared_hold_lift/before.md`), verbatim.
RECORDED_HOLDS = [
    "held by the factory coordinator (Desktop thread FCT-16, 2026-12-06 05:30 EST) on the operator's word to fix root "
    "causes in order: FAC-312 (the scoped gate), then FAC-313 and FAC-314, land first. This one (squiddy's answer on "
    "temporary folders) is next after them. Unblock by hand after FAC-312 has merged.",
    "held by the factory coordinator (Desktop thread FCT-17, 2026-12-06 13:18 EST) on the operator's word: everything "
    "stops and all attention goes to one fault, that a small change runs the whole suite. Only SEL-169 runs in "
    "seldon. Release with state=accepted when he says the lines are open.",
    "held by the factory coordinator (Desktop thread FCT-17, 2026-12-06 22:05 EST) on the operator's word: one task at "
    "a time on one fault. SEL-172 and SEL-174 run first. The dispatcher redrove this task at 13:20 EST three minutes "
    "after an earlier hold; if it does so again the coordinator leaves it. Release with state=accepted.",
    "SEL-194 reopen plan: FAC-326 applies SEL-158, which seldon SEL-170 (held) replaces under DN-024 decision 3; apply "
    "both once SEL-170 lands.",
]

OPERATOR_HOLD = "held by the factory coordinator on the operator's word: everything stops"

WAITED = {"seldon:e4087f82-ac9c-4230-9df4-f3088dcb3cd6":
          X.TargetState(state="completed", name="2026-12-05_SEL-158_the_spend_look",
                        description="SEL-158: the spend estimate is a look")}


# ══════════════════════════════════════════════════════════════════════════════
# The reading of a reason (no Neo4j)
# ══════════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("reason", RECORDED_HOLDS + [OPERATOR_HOLD, None, "", "   "])
def test_every_recorded_hold_and_a_reasonless_block_read_as_a_hold(reason):
    assert RD.block_for_waits(reason, WAITED) is False


@pytest.mark.parametrize("reason", [
    "waits on SEL-158",
    "Waits on seldon SEL-158",
    "waits on seldon:e4087f82",
    "waits on e4087f82-ac9c-4230-9df4-f3088dcb3cd6 (the spend look)",
])
def test_a_reason_that_says_it_waits_on_only_the_waited_tasks_is_for_the_waits(reason):
    assert RD.block_for_waits(reason, WAITED) is True


@pytest.mark.parametrize("reason", [
    "waits on SEL-170",                      # FAC-326's case: the task named is not one of the waits
    "waits on SEL-158 and SEL-170",          # one of them is not a wait
    "waits on seldon:6916f159",              # an id that is not a wait
    "waits on the operator",                 # names no task at all
    "waits on SEL-158 under AD-038-R9",      # anything that reads as another task's number keeps the hold
])
def test_a_waits_on_reason_naming_anything_but_the_waited_tasks_is_a_hold(reason):
    assert RD.block_for_waits(reason, WAITED) is False


# ══════════════════════════════════════════════════════════════════════════════
# The lift pass (Neo4j, two graphs)
# ══════════════════════════════════════════════════════════════════════════════

def _hold_records(project):
    return [e for e in _lines(project / STORE) if e["event_type"] == RD.EVENT_HOLD_KEPT]


@neo4j_tests
def test_an_operators_hold_on_a_task_whose_wait_is_satisfied_stays_blocked(
        neo4j_driver, waiting, other, domain_config):
    """(a) The filing's case: a hold placed for a reason other than the waits is not lifted when the waits are met."""
    target = _task(other, neo4j_driver, OTHER_DB, domain_config, "SEL-158: the spend look", state="completed")
    tid = _task(waiting, neo4j_driver, TEST_DATABASE, domain_config, "FAC-326")
    assert _invoke("wait-on", tid[:8], f"other:{target[:8]}").exit_code == 0
    assert _invoke("update", tid[:8], "--state", "blocked", "--reason", OPERATOR_HOLD).exit_code == 0

    assert RD.auto_redrive(waiting, neo4j_driver, TEST_DATABASE, domain_config) == []
    node = _node(neo4j_driver, TEST_DATABASE, tid)
    assert node["state"] == "blocked"
    assert node["block_reason"] == OPERATOR_HOLD
    kept = _hold_records(waiting)
    assert len(kept) == 1
    assert kept[0]["payload"]["task_id"] == tid
    assert kept[0]["payload"]["block_reason"] == OPERATOR_HOLD
    assert kept[0]["payload"]["waits"] == [f"other:{target}"]
    assert "seldon task update" in kept[0]["payload"]["clears"]

    # One record per hold, not one per pass.
    assert RD.auto_redrive(waiting, neo4j_driver, TEST_DATABASE, domain_config) == []
    assert len(_hold_records(waiting)) == 1

    # A hand lifts it, as before.
    assert _invoke("update", tid[:8], "--state", "accepted").exit_code == 0
    assert _node(neo4j_driver, TEST_DATABASE, tid)["state"] == "accepted"


@neo4j_tests
def test_a_waits_on_block_naming_a_task_that_is_not_a_wait_stays_blocked(
        neo4j_driver, waiting, other, domain_config):
    """FAC-326's shape: its wait (SEL-158) is met, its block says it waits on SEL-170, which is not a recorded wait."""
    target = _task(other, neo4j_driver, OTHER_DB, domain_config, "SEL-158: the spend look", state="completed")
    tid = _task(waiting, neo4j_driver, TEST_DATABASE, domain_config, "FAC-326")
    assert _invoke("wait-on", tid[:8], f"other:{target[:8]}").exit_code == 0
    assert _invoke("update", tid[:8], "--state", "blocked", "--reason", "waits on SEL-170").exit_code == 0

    assert RD.auto_redrive(waiting, neo4j_driver, TEST_DATABASE, domain_config) == []
    assert _node(neo4j_driver, TEST_DATABASE, tid)["state"] == "blocked"
    assert len(_hold_records(waiting)) == 1


@neo4j_tests
def test_a_block_written_for_the_wait_itself_is_still_lifted(neo4j_driver, waiting, other, domain_config):
    """(b) SEL-008's case is unchanged: a block that says it waits on the waited task is lifted when it is met."""
    target = _task(other, neo4j_driver, OTHER_DB, domain_config, "SQ-048", state="in_progress")
    tid = _task(waiting, neo4j_driver, TEST_DATABASE, domain_config, "HB-20")
    assert _invoke("wait-on", tid[:8], f"other:{target[:8]}").exit_code == 0
    assert _invoke("update", tid[:8], "--state", "blocked", "--reason", f"waits on other:{target[:8]}").exit_code == 0
    assert RD.auto_redrive(waiting, neo4j_driver, TEST_DATABASE, domain_config) == []

    transition_task(project_dir=other, driver=neo4j_driver, database=OTHER_DB, domain_config=domain_config,
                    artifact_id=target, current_state="in_progress", new_state="completed", actor="human")
    done = RD.auto_redrive(waiting, neo4j_driver, TEST_DATABASE, domain_config)
    assert [d["task_id"] for d in done] == [tid]
    assert done[0]["stop_reason"] == RD.WAITS_SATISFIED
    assert _node(neo4j_driver, TEST_DATABASE, tid)["state"] == "accepted"
    assert _hold_records(waiting) == []


@neo4j_tests
def test_a_dispatcher_claimed_block_keeps_r2s_rule(neo4j_driver, waiting, other, domain_config):
    """(c) A session the dispatcher halted is neither lifted by its waits nor recorded as a kept hold."""
    target = _task(other, neo4j_driver, OTHER_DB, domain_config, "SQ-048", state="completed")
    tid = _task(waiting, neo4j_driver, TEST_DATABASE, domain_config, "t")
    assert _invoke("wait-on", tid[:8], f"other:{target[:8]}").exit_code == 0
    for cur, nxt, kw in [("proposed", "accepted", {}),
                         ("accepted", "in_progress", {"claimed_by": "dispatcher:host:1"}),
                         ("in_progress", "blocked", {"block_reason": "dispatcher: session_failed"})]:
        transition_task(project_dir=waiting, driver=neo4j_driver, database=TEST_DATABASE, domain_config=domain_config,
                        artifact_id=tid, current_state=cur, new_state=nxt, actor="dispatcher", **kw)
    assert RD.auto_redrive(waiting, neo4j_driver, TEST_DATABASE, domain_config) == []
    assert _node(neo4j_driver, TEST_DATABASE, tid)["state"] == "blocked"
    assert _hold_records(waiting) == []


@neo4j_tests
def test_a_hold_set_while_the_waits_are_read_stands_and_the_next_task_is_still_lifted(
        neo4j_driver, waiting, other, domain_config, monkeypatch, capsys):
    """REVIEW-027 F-03: the other projects' graphs are read between a block's reason and its lift. A person who holds the
    task in that time is not overruled, and one task's refusal does not end the step for the tasks after it."""
    target = _task(other, neo4j_driver, OTHER_DB, domain_config, "SQ-048", state="completed")
    held, free = (_task(waiting, neo4j_driver, TEST_DATABASE, domain_config, name) for name in ("HB-20", "HB-21"))
    for tid in (held, free):
        assert _invoke("wait-on", tid[:8], f"other:{target[:8]}").exit_code == 0
        assert _invoke("update", tid[:8], "--state", "blocked", "--reason", f"waits on other:{target[:8]}").exit_code == 0
    read = X.read_targets

    def held_meanwhile(*a, **k):
        assert _invoke("update", held[:8], "--state", "blocked", "--reason", OPERATOR_HOLD).exit_code == 0
        return read(*a, **k)
    monkeypatch.setattr(X, "read_targets", held_meanwhile)

    done = RD.auto_redrive(waiting, neo4j_driver, TEST_DATABASE, domain_config)
    assert [d["task_id"] for d in done] == [free]
    node = _node(neo4j_driver, TEST_DATABASE, held)
    assert node["state"] == "blocked" and node["block_reason"] == OPERATOR_HOLD
    assert OPERATOR_HOLD in capsys.readouterr().err, "the pass says whose word stopped it"
