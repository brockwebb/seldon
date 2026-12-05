"""SEL-141 (AD-034 ADDENDUM 29): R39 counts every landing on main.

`cc_tasks/2026-12-04_SEL-141_r39_counts_every_landing_on_main.md`. AD-034-R39's two readers in `gate_plan`
(`merged_after`, the schedule's first exit; `_merged_on_full_pass`, the closure's second exit) read
`stations.finish_landed`, the one "landed on main" predicate SEL-135 made, so a `return_unfiled` or
`parts_not_in_merge` finish counts as main moving exactly as a `merged` one does. No Neo4j, no git: event lists only.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from seldon.core import gate_plan as GP
from seldon.core import stations as S

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)

GCFG = GP.load_gate_config({"slices": [{"name": "docs", "paths": ["docs/**"], "tests": "none"}],
                            "test_command": "true {tests}"}, "true")

FULL_PASS = {"source": "merge_gate", "gate": {"tier": "full", "ok": True}}
SCOPED_PASS = {"source": "merge_gate", "gate": {"tier": "scoped", "ok": True}}
FULL_FAIL = {"source": "merge_gate", "gate": {"tier": "full", "ok": False}}

#: The landed outcomes other than `merged`, the ones R39 read as "not main moving" before SEL-141.
OTHER_LANDINGS = [o for o in S.LANDED_OUTCOMES if o != "merged"]


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _ev(kind: str, payload: dict, at: datetime, eid: str) -> dict:
    return {"event_type": kind, "timestamp": _iso(at), "event_id": eid, "payload": payload}


def _red(at: datetime = NOW - timedelta(hours=1), eid: str = "r1") -> dict:
    return _ev(GP.EVENT_GATE_RUN, {"call_site": "scheduled", "tier": "full", "outcome": "fail",
                                   "failed_files": ["tests/test_x.py"], "commit": "c" * 40}, at, eid)


def _finish(outcome: str, evidence: dict | None = None, at: datetime = NOW - timedelta(minutes=30),
            eid: str = "f1") -> dict:
    return _ev("dispatch_finished", {"outcome": outcome, "merge": {"gate_evidence": evidence or {}}}, at, eid)


def test_the_other_landings_are_the_two_sel135_named():
    """The parametrisation below is only meaningful while the shared tuple holds these two."""
    assert set(OTHER_LANDINGS) == {"return_unfiled", "parts_not_in_merge"}


@pytest.mark.parametrize("outcome", OTHER_LANDINGS)
def test_merged_after_counts_a_landing_under_another_outcome(outcome):
    red = _red()
    assert GP.merged_after([red, _finish(outcome)], red) is True


@pytest.mark.parametrize("outcome", ["merge_blocked", "session_failed"])
def test_merged_after_does_not_count_a_finish_that_did_not_land(outcome):
    red = _red()
    assert GP.merged_after([red, _finish(outcome)], red) is False


def test_merged_after_does_not_count_a_landing_before_the_red_run():
    red = _red()
    assert GP.merged_after([_finish("return_unfiled", at=NOW - timedelta(hours=2)), red], red) is False


@pytest.mark.parametrize("outcome", OTHER_LANDINGS)
def test_a_landing_on_a_passing_full_gate_clears_the_red(outcome):
    assert GP._merged_on_full_pass(_finish(outcome, FULL_PASS)) is True
    assert GP.main_red([_red(), _finish(outcome, FULL_PASS)]) is None


@pytest.mark.parametrize("outcome", OTHER_LANDINGS)
@pytest.mark.parametrize("evidence", [SCOPED_PASS, FULL_FAIL], ids=["scoped_pass", "full_fail"])
def test_a_landing_on_a_scoped_or_failing_gate_does_not_clear_the_red(outcome, evidence):
    assert GP._merged_on_full_pass(_finish(outcome, evidence)) is False
    assert GP.main_red([_red(), _finish(outcome, evidence)])["event_id"] == "r1"


@pytest.mark.parametrize("outcome", ["merge_blocked", "session_failed"])
def test_a_finish_that_did_not_land_does_not_clear_the_red_even_on_a_full_pass(outcome):
    assert GP._merged_on_full_pass(_finish(outcome, FULL_PASS)) is False


@pytest.mark.parametrize("outcome", OTHER_LANDINGS)
def test_the_schedule_is_due_at_once_after_a_red_run_and_a_landing(outcome):
    events = [_red(), _finish(outcome, SCOPED_PASS)]
    assert GP.scheduled_due(events, GCFG, idle=False, now=NOW).startswith("main_red_merged")


def test_the_schedule_is_not_due_after_a_red_run_and_a_blocked_finish():
    assert GP.scheduled_due([_red(), _finish("merge_blocked")], GCFG, idle=False, now=NOW) is None
