"""REVIEW-019 F-01: a finish's own move of the task's state is a compare-and-set, as the claim's is since REVIEW-018.

A finish reads the task's state, writes its records, each of which waits for the event store's lock (up to
`event_store.lock_wait_s`), and then moves the task to `blocked` or `completed`. An operator's withdrawal that landed in
between was written over. `blocked` is the state the redrive and the regate pick work up from, so the machine could
launch or merge again what the operator had taken back. The stand-in for the operator is one act made after the
finish's read of the state.
"""
from __future__ import annotations

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from tests.dispatch_scaffold import NEO4J_DB, git, write_stub
from tests.test_no_gate_runs_under_the_filing_lock import Case, _env, _once, _payloads, _state, dc  # noqa: F401
from tests.test_review017_what_changed_during_a_pass_is_read_before_it_acts import _during, _withdraw
from tests.test_review018_a_withdrawal_is_never_written_over import _last_logged

pytestmark = pytest.mark.usefixtures("neo4j_available")


def test_a_task_withdrawn_while_its_failed_finish_is_written_stays_withdrawn(tmp_path, neo4j_driver, dc, monkeypatch, capfd):  # noqa: F811
    c = Case(tmp_path, neo4j_driver, dc, "r19_failed")
    write_stub(c.p, {c.stem: {"write": {"out/work.txt": "work\n"}, "exit": 1}})
    real, done = S._emit, []

    def emit(project_dir, session_id, event_type, payload):
        out = real(project_dir, session_id, event_type, payload)
        if event_type == D.EVENT_FINISHED and not done:
            done.append(payload["outcome"])
            _withdraw(c.p, neo4j_driver, dc, c.tid, "in_progress")
        return out
    monkeypatch.setattr(S, "_emit", emit)
    said = _once(c.p)
    assert done and done[0] != "merged", "the plant: the session failed"
    assert _state(neo4j_driver, c.tid) == _last_logged(c.p, c.tid) == "withdrawn", said
    assert "BLOCK FAILED" not in said + "".join(capfd.readouterr()), "a kept withdrawal is not a failed block"
    _once(c.p)
    assert len(_payloads(c.p, D.EVENT_LAUNCHED, c.tid)) == 1, "withdrawn work was launched again"


def test_a_task_withdrawn_while_its_merge_is_recorded_stays_withdrawn(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    """The merge landed before the withdrawal, so it stands and is recorded; the operator's word on the task stands too."""
    c = Case(tmp_path, neo4j_driver, dc, "r19_merged")
    _during(monkeypatch, W, "parts_reading", lambda: _withdraw(c.p, neo4j_driver, dc, c.tid, "in_progress"))
    said = _once(c.p)
    assert git(c.p, "show", "main:out/work.txt").stdout == "work\n", "the plant: the branch landed"
    assert _state(neo4j_driver, c.tid) == _last_logged(c.p, c.tid) == "withdrawn", said
    (finish,) = c.finishes()
    assert finish["outcome"] == "merged" and finish["graph_state_observed"] == "withdrawn", finish
    with neo4j_driver.session(database=NEO4J_DB) as s:
        at = s.run("MATCH (t:ResearchTask {artifact_id: $i}) RETURN t.completed_at AS a", i=c.tid).single()["a"]
    assert at is None, "a refused completion left its completion time"
