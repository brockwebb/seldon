"""SEL-328 (AD-034-R41 as amended by ADDENDUM 59; factory filing 454661b4): a task the dispatcher merged and then held
`return_unfiled (merged)` completes on the pass that finds its return filed.

`cc_tasks/2026-12-26_SEL-328_a_merged_task_held_for_its_unfiled_return_is_completed_by_the_dispatch.md`.

The incident: squiddy SQ-267 merged on a scoped `gate_run` and was blocked at the same finish because critical-thinking-ai
refused its return. SQ-278 filed the return; `seldon cc complete` then refused `blocked_ungated`, because `merged_finish`
asked a full gate of a merge that `merge_completion` accepts at the finish, and nothing re-read the block. SQ-180 and
SQ-183 stood the same way for 23 days.

Each scenario writes the records a real finish writes, in its order (the block, then `dispatch_finished`), beside a real
merge commit on main, a real consumer repository and its own graph.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.cc import cc_group, register_task_file
from seldon.commands.dispatch import dispatch_group
from seldon.config import load_project_config
from seldon.core import completion_gate as CG
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import returns as RT
from seldon.core import stations as Q
from seldon.core.artifacts import R41Refused, transition_task, update_artifact, walk_to_completed
from seldon.core.events import append_event, make_event, read_events
from tests.dispatch_scaffold import NEO4J_DB, add_task, git, make_project, register, run_cli, write_stub
from tests.test_sel008_cross_project_waits_and_block_reason import domain_config, other_db  # noqa: F401  (fixtures)
from tests.test_sel013r_answers_files_its_return import _repo
from tests.test_sel023_filing_kind_hand_dispatch_file_and_push import FILING, _numbered_consumer_task, _prop, _write

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

FILING_STEM = "2026-12-25_consumer_filing_asks_for_a_link"
STEM = "sel328_answering"
REL = f"cc_tasks/{STEM}.md"
SECTION = "# RESULT\n\nLanded.\n\n## For consumer\n\n**Title:** apply what proj landed\n\n1. Apply it.\n"
FIRST_REFUSAL = "return_unfiled: consumer refused the return: concurrency_undeclared: Touches item"


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


def _event(p: Path, kind: str, payload: dict) -> str:
    ev = make_event(kind, "dispatcher", "accepted", payload)
    append_event(p, ev)
    return ev["event_id"]


def _scoped_run(p: Path, tid: str) -> dict:
    """The evidence SQ-267 merged on: a passing, clean, bounded `gate_run`."""
    eid = _event(p, GP.EVENT_GATE_RUN, {"task_id": tid, "call_site": "stop_gate", "tier": GP.TIER_SCOPED,
                                        "reason": "bounded: budget", "outcome": GP.OUTCOME_PASS, "dirty": False,
                                        "tree": "0" * 40, "branch": "worktree-t"})
    return {"source": "gate_run", "event_id": eid, "tier": GP.TIER_SCOPED, "reason": "bounded: budget"}


def _stop_gate(p: Path, tid: str, *, deferred: bool) -> dict:
    eid = _event(p, Q.EVENT_STOP_GATE, {"task_id": tid, "verdict": "pass", **(
        {"gate": {"tier": GP.TIER_FULL, "reason": "no_slices", "deferred": "merge_round"}} if deferred else {})})
    return {"source": "stop_gate", "event_id": eid, "checks_run": 1, "checks_evidential": 1}


class Held:
    """A task merged and blocked `return_unfiled (merged)`, its RESULT already able to make a return."""

    def __init__(self, tmp_path, driver, dc, other, *, evidence=_scoped_run, **project):
        self.driver, self.dc = driver, dc
        self.p = p = make_project(tmp_path, **project)
        self.config = load_project_config(p)
        self.consumer = _repo(tmp_path / "consumer", "consumer", other, origin=True)
        _numbered_consumer_task(self.consumer, driver, dc)
        self.filing = register_task_file(
            project_dir=p, config=self.config, driver=driver, database=NEO4J_DB, domain_config=dc, session_id=None,
            task_path=_write(p, f"cc_tasks/{FILING_STEM}.md", FILING), actor="desktop",
            allow_untracked=True)["artifact_id"]
        add_task(p, STEM, f"**Answers:** proj:{FILING_STEM}\n")
        self.tid = register(p, driver, dc, STEM, "2026-12-25T00:00:00Z")
        write_stub(p, {})
        self.to("accepted", "in_progress")
        _event(p, D.EVENT_LAUNCHED, {"task_id": self.tid, "source_file": REL, "child_session_id": "c"})
        ev = evidence(p, self.tid)
        _write(p, f"cc_tasks/{STEM}_RESULT.md", SECTION)
        git(p, "add", f"cc_tasks/{STEM}_RESULT.md")
        git(p, "commit", "-q", "-m", "the task's work", "--", f"cc_tasks/{STEM}_RESULT.md")
        self.commit = git(p, "rev-parse", "HEAD").stdout.strip()
        self.to("blocked", reason=W.unfiled_block_reason(FIRST_REFUSAL))
        stop = {"stop_gate": {"verdict": "pass", "event_id": ev["event_id"]}} if ev["source"] == "stop_gate" else {}
        _event(p, D.EVENT_FINISHED, {
            "task_id": self.tid, "source_file": REL, "result_path": f"cc_tasks/{STEM}_RESULT.md",
            "branch": "worktree-t", "outcome": "return_unfiled", "ok": False, **stop,
            "merge": {"commit": self.commit, "attempts": 1, "gate_evidence": ev}})
        git(p, "commit", "-q", "-am", "the finish's records")

    def to(self, *states, actor="dispatcher", reason=None):
        for new in states:
            transition_task(project_dir=self.p, driver=self.driver, database=NEO4J_DB, domain_config=self.dc,
                            artifact_id=self.tid, current_state=self.prop("state"), new_state=new, actor=actor,
                            authority="accepted", block_reason=reason if new == "blocked" else None)

    def prop(self, key, tid=None):
        return _prop(self.driver, tid or self.tid, key, NEO4J_DB)

    def file_return(self, monkeypatch):
        """As a later session's `seldon cc return` filed SQ-267's: the filing it answers stayed open."""
        with monkeypatch.context() as m:
            m.setattr(RT, "work_on_main", lambda *a: False)
            out = RT.write_return(self.p, self.config, self.p / REL, self.tid)
        assert out["status"] == "written" and not out["problems"], out
        assert self.prop("state", self.filing) != "completed"
        return out

    def act(self) -> list:
        cfg = D.load_dispatch_config(self.p, self.config)
        return W.complete_returned(self.p, self.config, self.driver, NEO4J_DB, self.dc, "s1", cfg)

    def events(self, kind) -> list:
        return [e for e in read_events(self.p) if e["event_type"] == kind]


@pytest.fixture
def held(tmp_path, neo4j_driver, domain_config, other_db):  # noqa: F811
    return lambda **k: Held(tmp_path, neo4j_driver, domain_config, other_db, **k)


# ======================================================================== the hold ends

@neo4j_tests
@pytest.mark.parametrize("lanes", [1, 2])
def test_a_pass_completes_the_task_and_closes_its_filing_with_no_session(held, monkeypatch, lanes):
    h = held(dispatch_extra={"max_parallel": lanes, "gate_command": "true"} if lanes > 1 else None)
    h.file_return(monkeypatch)
    launches = len(h.events(D.EVENT_LAUNCHED))
    res = run_cli(h.p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert h.prop("state") == "completed", res.output
    assert h.prop("completion_merge") == h.commit
    assert h.prop("completion_evidence") == "gate_run" and h.prop("completion_gate_kind") == "gate_run"
    assert h.prop("completed_at")
    assert h.prop("state", h.filing) == "completed"
    assert h.prop(RT.CLOSED_BY_TASK, h.filing) == f"proj:{h.tid}"
    assert len(h.events(D.EVENT_LAUNCHED)) == launches, "it starts no session"
    assert git(h.p, "status", "--porcelain").stdout == "", "the pass commits its own lines"
    said = len(read_events(h.p))
    assert h.act() == [] and len(read_events(h.p)) == said, "nothing is left to do"


@neo4j_tests
def test_cc_complete_admits_the_same_merge(held, monkeypatch):
    h = held()
    h.file_return(monkeypatch)
    res = run_cli(h.p, cc_group, ["complete", REL])
    assert res.exit_code == 0, res.output
    assert h.prop("state") == "completed" and h.prop("completion_merge") == h.commit


@neo4j_tests
def test_a_return_filed_late_from_a_branch_closes_its_filing_at_once(held, monkeypatch):
    """The merge has happened, so no later merge would close it (`work_on_main`)."""
    h = held()
    monkeypatch.setattr(RT, "_git", lambda root, *a, _g=RT._git: (
        type("R", (), {"stdout": "worktree-later\n", "returncode": 0})() if a[:2] == ("rev-parse", "--abbrev-ref")
        else _g(root, *a)))
    out = RT.write_return(h.p, h.config, h.p / REL, h.tid)
    assert out["filings_closed"] == [h.filing] and RT.FILINGS_CLOSE_AT_MERGE not in out, out


# ======================================================================== the hold stays, and says why

@neo4j_tests
def test_an_unfiled_return_keeps_the_block_and_the_reason_says_todays_refusal_once(held):
    h = held()
    assert "concurrency_undeclared" in h.prop("block_reason")
    (row,) = h.act()
    assert row["completed"] is False and h.prop("state") == "blocked"
    reason = h.prop("block_reason")
    assert reason.startswith("dispatcher: return_unfiled (merged): ") and "concurrency_undeclared" not in reason
    assert "no task in" in reason
    said = len(read_events(h.p))
    h.act()
    assert len(read_events(h.p)) == said, "a refusal that has not changed is not written again"
    assert h.prop("state", h.filing) != "completed"


@neo4j_tests
def test_a_merge_on_evidence_since_ruled_short_stays_held_and_says_so(held, monkeypatch):
    """SEL-112's shape: merged on a Stop gate whose plan deferred the gate (SEL-132, SEL-293)."""
    h = held(evidence=lambda p, tid: _stop_gate(p, tid, deferred=True))
    h.file_return(monkeypatch)
    h.act()
    reason = h.prop("block_reason")
    assert h.prop("state") == "blocked" and h.prop("state", h.filing) != "completed"
    assert reason.startswith("dispatcher: return_unfiled (merged): its return is filed; ") and "deferred" in reason
    remedy = D.held_remedy(h.tid, reason, REL)
    assert "seldon gate main" in remedy and "seldon cc return" not in remedy and "redrive" not in remedy


@neo4j_tests
@pytest.mark.parametrize("how", ["a new block", "a new reason"])
def test_a_block_a_person_wrote_is_never_touched(held, monkeypatch, how):
    h = held()
    h.file_return(monkeypatch)
    if how == "a new block":
        h.to("in_progress", "blocked", actor="human", reason=W.unfiled_block_reason(FIRST_REFUSAL))
    else:
        update_artifact(project_dir=h.p, driver=h.driver, database=NEO4J_DB, artifact_id=h.tid,
                        properties={"block_reason": "held for the operator's word"}, actor="human",
                        authority="accepted")
    before, reason = len(read_events(h.p)), h.prop("block_reason")
    assert h.act() == []
    assert h.prop("state") == "blocked" and h.prop("block_reason") == reason
    assert len(read_events(h.p)) == before


@neo4j_tests
def test_a_hold_set_while_the_filing_is_closed_is_not_completed_over(held, monkeypatch, capsys):
    """REVIEW-027 F-04: the consumer is read and the filing closed between the block's reason and the completion."""
    h, word = held(), "held for the operator's word"
    h.file_return(monkeypatch)
    close = RT.close_at_merge

    def held_meanwhile(*a, **k):
        update_artifact(project_dir=h.p, driver=h.driver, database=NEO4J_DB, artifact_id=h.tid,
                        properties={"block_reason": word}, actor="human", authority="accepted")
        return close(*a, **k)
    monkeypatch.setattr(RT, "close_at_merge", held_meanwhile)
    (row,) = h.act()
    assert row["completed"] is False
    assert h.prop("state") == "blocked" and h.prop("block_reason") == word
    assert word in capsys.readouterr().err, "the pass says whose word stopped it"
    assert h.act() == [], "the next pass leaves it to the person too"


@neo4j_tests
def test_an_unreadable_consumer_changes_nothing_and_does_not_stop_the_next_task(held, monkeypatch, capsys):
    h = held()
    h.file_return(monkeypatch)
    before = h.prop("block_reason")

    def down(*a, **k):
        raise ConnectionError("planted: the consumer's graph is down")
    monkeypatch.setattr(RT, "find_return", down)
    (row,) = h.act()
    assert row["completed"] is False and "planted" in row["error"]
    assert h.prop("state") == "blocked" and h.prop("block_reason") == before
    assert "planted" in capsys.readouterr().err


@neo4j_tests
def test_a_filing_that_will_not_close_keeps_the_task_for_the_next_pass(held, monkeypatch):
    h = held()
    h.file_return(monkeypatch)
    with monkeypatch.context() as m:
        def boom(*a, **k):
            raise RT.ReturnError("planted: not closed")
        m.setattr(RT, "close_at_merge", boom)
        h.act()
        assert h.prop("state") == "blocked" and "planted: not closed" in h.prop("block_reason")
    h.act()
    assert h.prop("state") == "completed" and h.prop("state", h.filing) == "completed"


@neo4j_tests
def test_the_guard_asks_for_the_return_on_every_way_to_completed(held, monkeypatch):
    """`seldon task close` never asked whether the return is filed; the wider evidence must not open that way."""
    h = held()

    def close():
        walk_to_completed(project_dir=h.p, driver=h.driver, database=NEO4J_DB, domain_config=h.dc,
                          artifact_id=h.tid, current_state=h.prop("state"), actor="cc")
    with pytest.raises(R41Refused, match="no task in"):
        close()
    assert h.prop("state") == "blocked"
    h.file_return(monkeypatch)
    close()
    assert h.prop("state") == "completed"


def test_a_failure_of_the_step_is_said_and_the_pass_goes_on(monkeypatch, capsys):
    def boom(*a, **k):
        raise RuntimeError("planted")
    monkeypatch.setattr(W, "complete_returned", boom)
    S._complete_returned(None, None, None, None, None, None, None)
    assert "planted" in capsys.readouterr().err


def test_one_definition_says_what_evidence_was_ruled_short():
    record = {"gate": {"tier": GP.TIER_FULL, "reason": "no_slices", "deferred": W.DEFERRED_TO_MERGE_ROUND}}
    asked = {"gate": {**record["gate"], "reason": "requested: **Gate:** full"}}
    checks, scoped = {"source": "stop_gate"}, {"source": "gate_run", "tier": GP.TIER_SCOPED}
    assert CG.ruled_short(checks, record) and not CG.ruled_short(scoped, record)
    assert CG.ruled_short(scoped, asked) and not CG.ruled_short({**scoped, "tier": GP.TIER_FULL}, asked)
    assert not CG.ruled_short(checks, None) and not CG.ruled_short(checks, {"gate": json.loads("null")})
