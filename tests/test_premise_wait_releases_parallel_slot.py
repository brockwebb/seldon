"""SEL-137: a task whose launch premise waits gives its slot to the next task in the same parallel pass, and the
last-pass record says what the pass did.

`cc_tasks/2026-12-04_SEL-137_filings_0cb59fb7_and_de4c18d2_are_answered_a_task_whose_premise_waits_gives_its_slot_to_the_next_task_in_the_same_parallel_pass.md`,
answering factory's filings `0cb59fb7` (FAC-173, premise `until 2026-12-16`, stood first in the queue and every pass
for 4.6 hours launched nothing) and `de4c18d2` (DIAG-004: the parallel pass planned first and reviewed premises only
for the rows its plan chose, so a `premise_waiting` row, which writes no Issue, was chosen again on every pass and kept
its slot and every deferral behind it; and no record held a pass's outcome).

Prior art (AD-038-R47's own): Airflow's sensor in `mode="reschedule"`, where a condition not yet true releases its
worker slot; Kubernetes' scheduler, which sets an unschedulable pod aside and schedules the queue's next pod in the
same cycle. The serial pass already did this (`review_launches(..., want=1)` reviews the next row).

Every pass is a real `seldon dispatch once` against a scratch repository and the per-process test database; a launch
starts a real detached supervisor running the stub `claude`. Zero model calls.
"""
from __future__ import annotations

import json

import pytest

from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import stations as Q
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, write_stub,
)
from tests.test_dispatch_parallel import _wait_settled

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

PARALLEL = {"max_parallel": 2, "gate_command": "test ! -e RED",
            "resources": {"neo4j": {"paths": []}}, "merge_lock_timeout_s": 60, "gate_timeout_s": 60}
#: A launch premise that does not hold until a date far ahead: it waits (AD-038-R47), and its wait does not expire.
WAITING = ("**Premises:**\n- premise: the day has come (2099-01-01 or later) | "
           "check: test -f .seldon/day_has_come | at: launch\n")
#: The fields the last-pass record carried before SEL-137; every one is kept.
RECORD_FIELDS = {"at", "open", "candidates", "claim_in_flight", "refused", "dirty_paths", "lines"}


def _task(touches: str, waits: bool = False) -> str:
    return f"**Exclusive:** no\n**Touches:** {touches}\n" + (WAITING if waits else "")


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def opted_in(monkeypatch):
    """AD-037-R9's opt-in stands in here (its hold is `tests/test_dispatch_parallel_held.py`)."""
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


def _once(p) -> str:
    res = run_cli(p, S.dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _last(p) -> dict:
    return D.read_last_pass(p, D.load_dispatch_config(p))


def _launched(p) -> list:
    return [e["payload"]["task_id"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]


def _waits(p) -> list:
    return [e["payload"]["task_id"] for e in read_events(p) if e["event_type"] == D.EVENT_REFUSED
            and (e.get("payload") or {}).get("reason") == Q.REFUSED_PREMISE_WAITING]


def _issues(driver) -> int:
    with driver.session(database=NEO4J_DB) as s:
        return s.run("MATCH (i:Issue) RETURN count(i) AS n").single()["n"]


def _status(p) -> dict:
    res = run_cli(p, S.dispatch_group, ["status", "--json"])
    assert res.exit_code == 0, res.output
    return json.loads(res.output)


# ================================================================== Part A step 1: the three cases

def test_a_waiting_premise_gives_its_slot_to_the_task_deferred_behind_it(tmp_path, neo4j_driver, dc, opted_in):
    """FAC-173's stall: the first-ordered task waits on its premise and the second waits (overlap) on it. One pass
    launches the second, writes no Issue for the first, and the first is still waiting and eligible after."""
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    add_task(p, "w", _task("out/shared/", waits=True))
    add_task(p, "b", _task("out/shared/"))
    write_stub(p, {"b": {"write": {"out/shared/b.txt": "b\n"}}})
    tw = register(p, neo4j_driver, dc, "w", "2026-12-04T00:00:01Z")
    tb = register(p, neo4j_driver, dc, "b", "2026-12-04T00:00:02Z")

    out = _once(p)
    assert out.count("launching") == 1, out
    assert _launched(p) == [tb], out
    assert _waits(p) == [tw] and _issues(neo4j_driver) == 0
    last = _last(p)
    assert last["outcome"] == "launched", last
    assert set(last["premise_waits"]) == {tw}, last
    _wait_settled(p, neo4j_driver, ["b"])
    assert task_states(neo4j_driver) == {"w": "proposed", "b": "completed"}

    # The next pass reviews the waiting task again; it waits again (one record per episode), and it is still eligible:
    # no Issue holds it, so it launches on the first pass its premise holds.
    status = _status(p)
    assert tw in status["eligible"] and tw in status["premise_waits"], status["eligible"]
    out = _once(p)
    assert f"waiting {tw[:8]}" in out and "launching" not in out, out
    assert _waits(p) == [tw] and _issues(neo4j_driver) == 0
    assert _last(p)["outcome"] == "premise_waiting"


def test_a_waiting_premise_and_an_unrelated_task_are_both_reviewed_and_the_unrelated_one_launches(
        tmp_path, neo4j_driver, dc, opted_in):
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    add_task(p, "w", _task("out/w/", waits=True))
    add_task(p, "c", _task("out/c/"))
    write_stub(p, {"c": {"write": {"out/c/c.txt": "c\n"}}})
    tw = register(p, neo4j_driver, dc, "w", "2026-12-04T00:00:01Z")
    tc = register(p, neo4j_driver, dc, "c", "2026-12-04T00:00:02Z")

    out = _once(p)
    assert f"waiting {tw[:8]}" in out and _launched(p) == [tc], out
    assert _issues(neo4j_driver) == 0
    assert _last(p)["outcome"] == "launched" and set(_last(p)["premise_waits"]) == {tw}
    _wait_settled(p, neo4j_driver, ["c"])


def test_every_eligible_premise_waits_nothing_launches_and_the_record_says_premise_waiting(
        tmp_path, neo4j_driver, dc, opted_in):
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    add_task(p, "w1", _task("out/shared/", waits=True))
    add_task(p, "w2", _task("out/shared/", waits=True))
    add_task(p, "w3", _task("out/other/", waits=True))
    t1 = register(p, neo4j_driver, dc, "w1", "2026-12-04T00:00:01Z")
    t2 = register(p, neo4j_driver, dc, "w2", "2026-12-04T00:00:02Z")
    t3 = register(p, neo4j_driver, dc, "w3", "2026-12-04T00:00:03Z")

    out = _once(p)
    assert "launching" not in out and _launched(p) == [], out
    assert sorted(_waits(p)) == sorted([t1, t2, t3]) and _issues(neo4j_driver) == 0, out
    # Step 3: the record, read after the pass, carries the outcome and the waits, and every field it carried before.
    last = _last(p)
    assert last["outcome"] == "premise_waiting", last
    assert set(last["premise_waits"]) == {t1, t2, t3}, last
    assert last["premise_waits"][t1]["waiting"][0]["until"] == "2099-01-01", last
    assert RECORD_FIELDS <= set(last), last
    assert last["candidates"] == 3 and last["refused"] == [] and last["claim_in_flight"] is False, last


# ================================================================== Part A step 3: the closed set at every pass end

def test_the_serial_pass_records_its_outcome_too(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path)
    out = _once(p)
    assert "nothing eligible" in out
    assert _last(p)["outcome"] == "nothing_eligible" and _last(p)["premise_waits"] == {}
    add_task(p, "w", WAITING)
    tw = register(p, neo4j_driver, dc, "w", "2026-12-04T00:00:01Z")
    out = _once(p)
    assert f"waiting {tw[:8]}" in out, out
    assert _last(p)["outcome"] == "premise_waiting" and set(_last(p)["premise_waits"]) == {tw}


def test_a_pass_that_evaluates_nothing_records_why(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path)
    _once(p)
    cfg = D.load_dispatch_config(p)
    before = _last(p)

    stop = D.config_path(p, cfg["stop_file"])
    stop.write_text("")
    _once(p)
    last = _last(p)
    assert last["outcome"] == "stopped" and last["outcome_detail"] == "stop_file", last
    # The evaluation it did not make is not invented: the newest evaluation's fields stay, with their own `at`.
    assert last["at"] == before["at"] and RECORD_FIELDS <= set(last) and last["premise_waits"] == {}
    stop.unlink()

    lease = D.Lease(D.config_path(p, cfg["lease_file"]), kind=D.LOCK_PASS_LEASE).__enter__()
    try:
        assert "lease held by" in _once(p)
    finally:
        lease.__exit__(None, None, None)
    assert _last(p)["outcome"] == "lease_held"

    import yaml
    conf = yaml.safe_load((p / "seldon.yaml").read_text())
    conf["dispatch"]["enabled"] = False
    (p / "seldon.yaml").write_text(yaml.safe_dump(conf))
    _once(p)
    assert _last(p)["outcome"] == "disabled"


def test_the_outcome_set_is_closed():
    assert S.PASS_OUTCOMES == ("launched", "nothing_eligible", "nothing_launched", "premise_waiting", "premise_false",
                               "stopped", "disabled", "lease_held", "refused")
    with pytest.raises(ValueError):
        S._record_outcome(None, {}, "launching")
