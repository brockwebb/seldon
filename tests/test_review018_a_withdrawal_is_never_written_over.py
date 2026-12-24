"""REVIEW-018 F-01: a pass's move of a task's state is a compare-and-set.

REVIEW-017 (F-01, F-02) had the claim and the regate read the task's state again just before they write it. The write
itself then waits for the event store's lock, up to `event_store.lock_wait_s` (300 s) while a merge round holds it, and
an operator's withdrawal that waits on the same lock can be granted it first. The pass then wrote `in_progress` over
`withdrawn`, and launched or merged work the operator had taken back. The stand-in for that operator is one act made
after the pass's last read.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import artifacts as A
from seldon.core import dispatch as D
from seldon.core import redrive as RD
from seldon.core.events import append_event, last_state, make_event, read_events
from tests.dispatch_scaffold import NEO4J_DB, git, run_cli
from tests.test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone import _payloads, _state, dc  # noqa: F401
from tests.test_no_gate_runs_under_the_filing_lock import Case, _unpassed
from tests.test_review017_what_changed_during_a_pass_is_read_before_it_acts import (  # noqa: F401
    _during, _env, _one_task, _withdraw)

pytestmark = pytest.mark.usefixtures("neo4j_available")


def _last_logged(p, tid):
    return [e["payload"]["to_state"] for e in read_events(p) if e["event_type"] == "artifact_state_changed"
            and e["payload"]["artifact_id"] == tid][-1]


@pytest.mark.parametrize("mode", ["serial", "parallel"])
def test_a_task_withdrawn_after_the_claims_last_read_is_not_launched(tmp_path, neo4j_driver, dc, monkeypatch, mode):  # noqa: F811
    p, tid = _one_task(tmp_path, neo4j_driver, dc, mode)
    _during(monkeypatch, S, "_claim_refusal", lambda: _withdraw(p, neo4j_driver, dc, tid, "proposed"))
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert _payloads(p, D.EVENT_LAUNCHED, tid) == [], "the pass launched work the operator had withdrawn"
    assert _state(neo4j_driver, tid) == _last_logged(p, tid) == "withdrawn", res.output
    (refused,) = _payloads(p, D.EVENT_REFUSED, tid)
    assert refused["reason"] == "claim_failed" and "withdrawn" in refused["error"], refused


def test_kept_work_withdrawn_after_the_regates_last_read_is_not_merged(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    c = Case(tmp_path, neo4j_driver, dc, "r18_regate")
    _unpassed(c, monkeypatch, "serial")
    checked = []
    _during(monkeypatch, W, "run_task_checks", lambda: checked.append(True))
    real = S._state_of

    def state_of(driver, database, task_id):
        out = real(driver, database, task_id)
        if checked and checked.pop():
            _withdraw(c.p, neo4j_driver, dc, c.tid, "blocked")
        return out
    monkeypatch.setattr(S, "_state_of", state_of)
    n = len(c.finishes())
    res = run_cli(c.p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert _payloads(c.p, W.EVENT_REGATED, c.tid)[-1]["outcome"] == "pass", "the plant: its checks passed"
    assert git(c.p, "show", "main:out/work.txt", check=False).returncode != 0, "withdrawn work was merged"
    assert _state(neo4j_driver, c.tid) == "withdrawn" and len(c.finishes()) == n, res.output


def test_a_task_withdrawn_after_the_redrives_read_is_not_redriven(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p, tid = _one_task(tmp_path, neo4j_driver, dc, "serial")
    for a, b, kw in (("proposed", "accepted", {}), ("accepted", "in_progress", {}),
                     ("in_progress", "blocked", {"block_reason": "a stop"})):
        A.transition_task(project_dir=p, driver=neo4j_driver, database=NEO4J_DB, domain_config=dc, artifact_id=tid,
                          current_state=a, new_state=b, actor="human", **kw)
    _during(monkeypatch, A, "plan_task_transition", lambda: _withdraw(p, neo4j_driver, dc, tid, "blocked"))
    with pytest.raises(RD.RedriveRefused, match="withdrawn"):
        RD.redrive(p, neo4j_driver, NEO4J_DB, dc, tid, "dispatcher")
    assert _state(neo4j_driver, tid) == _last_logged(p, tid) == "withdrawn"
    assert _payloads(p, RD.EVENT_REDRIVE, tid) == [], "a refused redrive left its record"


def test_a_change_the_graph_does_not_show_yet_is_read_from_the_log(tmp_path, neo4j_driver, dc):  # noqa: F811
    """Another writer appends, then projects: between the two only the log holds its change."""
    p, tid = _one_task(tmp_path, neo4j_driver, dc, "serial")
    append_event(p, make_event("artifact_state_changed", "human", "accepted",
                               {"artifact_id": tid, "artifact_type": "ResearchTask", "from_state": "proposed",
                                "to_state": "withdrawn"}))
    assert _state(neo4j_driver, tid) == "proposed", "the plant: the graph lags"
    n = len(read_events(p))
    row = SimpleNamespace(task_id=tid, state="proposed").__dict__
    out = S._claim(p, neo4j_driver, NEO4J_DB, dc, None, row, D.load_dispatch_config(p))
    assert not out["ok"] and "withdrawn" in out["error"], out
    assert len(read_events(p)) == n, "a refused claim wrote to the log"


def test_every_event_that_sets_a_state_is_read(tmp_path):
    """The three a rebuild applies: a creation, a transition, and an update that carries `state` (how a repair sets it)."""
    store = tmp_path / "seldon_events.jsonl"
    store.write_text("", encoding="utf-8")
    assert last_state(store, "t-1") is None
    for kind, payload, now in (
            ("artifact_created", {"artifact_id": "t-1", "to_state": "proposed"}, "proposed"),
            ("artifact_state_changed", {"artifact_id": "t-1", "to_state": "accepted"}, "accepted"),
            ("artifact_state_changed", {"artifact_id": "t-2", "to_state": "completed", "why": "t-1"}, "accepted"),
            ("artifact_updated", {"artifact_id": "t-1", "properties": {"note": "the state is fine"}}, "accepted"),
            ("artifact_updated", {"artifact_id": "t-1", "properties": {"state": "blocked"}}, "blocked"),
            ("dispatch_redrive", {"task_id": "t-1", "to_state": "accepted"}, "blocked")):
        append_event(tmp_path, make_event(kind, "human", "accepted", payload))
        assert last_state(store, "t-1") == now, kind
