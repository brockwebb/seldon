"""SEL-111 Part A (AD-034-R41 as amended by SEL-111): a task completes only on Parts its merged launch recorded.

`cc_tasks/2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_
filings_at_the_merge.md` Part A, and its ADDENDUM 01 (the pass's R30 landing of a dead supervisor's task).

hazbrief-mcp HB-246: round one recorded `part_complete` on a branch that was kept, not merged; round three reset to
main, recorded no `part_complete`, its Stop gate had nothing to run and passed, the merge landed one file (its RESULT)
and the finish walked the task to `completed`. A completion is a claim that the Parts' work is on main (two-phase
commit: a participant's vote is not the commit, Gray and Reuter 1993 ch. 7), so the merging launch must have recorded
every declared Part, or an earlier launch whose branch main contains must have.

Every scenario is made for real: the scaffold's stub `claude` runs the session, `seldon dispatch part-complete` and the
Stop hook are the real commands, and the dispatcher's pass merges.
"""
from __future__ import annotations

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub
from tests.test_sel114_supervisor_lost import _died_at_its_merge, _reap

ONE_PART = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n- `check: test -f out/work.txt`\n"
TWO_PARTS = ("**Parts:** A 0.5, B 0.5.\n\n## Part A: the first\n\nAcceptance:\n- `check: test -f out/a.txt`\n\n"
             "## Part B: the second\n\nAcceptance:\n- `check: test -f out/b.txt`\n")


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _payloads(p, kind):
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _task(neo4j_driver, task_id):
    with neo4j_driver.session(database=NEO4J_DB) as s:
        return dict(s.run("MATCH (t:ResearchTask {artifact_id: $i}) RETURN t.state AS state, "
                          "t.block_reason AS reason", i=task_id).single())


def _last_finish(p, tid):
    return [f for f in _payloads(p, D.EVENT_FINISHED) if f.get("task_id") == tid][-1]


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res


@pytest.mark.usefixtures("neo4j_available")
def test_hb246_a_merge_whose_launch_recorded_no_part_does_not_complete(tmp_path, neo4j_driver, dc):
    """HB-246's shape: an earlier launch recorded Part A on a branch that was kept; the later launch merges with no
    `part_complete`. The merge stands (main holds the RESULT); the task is `blocked` `parts_not_in_merge`, naming A."""
    p = make_project(tmp_path)
    stem = "sel111_hb246"
    add_task(p, stem, ONE_PART)
    tid = register(p, neo4j_driver, dc, stem, "2026-12-02T00:00:00Z")
    # Round one: the work and its Part recorded, then the session fails, so its branch is kept and never merged.
    write_stub(p, {stem: {"write": {"out/work.txt": "work\n"}, "part_complete": ["A"], "stop_hook": True,
                          "exit": 1, "worktree_name": "r1"}})
    _once(p)
    assert _task(neo4j_driver, tid)["state"] == "blocked"
    assert git(p, "merge-base", "--is-ancestor", "worktree-r1", "main", check=False).returncode != 0
    res = run_cli(p, dispatch_group, ["redrive", tid[:8]])
    assert res.exit_code == 0, res.output
    # Round two: a fresh tree from main, a RESULT and nothing else; no Part declared, so the Stop gate runs nothing.
    write_stub(p, {stem: {"stop_hook": True, "exit": 0, "worktree_name": "r2"}})
    _once(p)

    fin = _last_finish(p, tid)
    assert fin["outcome"] == W.PARTS_NOT_IN_MERGE, fin
    assert fin["parts"]["missing"] == ["A"], fin["parts"]
    task = _task(neo4j_driver, tid)
    assert task["state"] == "blocked", task
    assert W.PARTS_NOT_IN_MERGE in task["reason"] and "A" in task["reason"], task
    # The merge is kept: main holds the round's RESULT and not the kept branch's work.
    assert git(p, "show", f"main:cc_tasks/{stem}_RESULT.md").returncode == 0
    assert git(p, "show", "main:out/work.txt", check=False).returncode != 0


@pytest.mark.usefixtures("neo4j_available")
def test_the_ordinary_merge_that_recorded_its_part_completes_as_before(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path)
    stem = "sel111_ordinary"
    add_task(p, stem, ONE_PART)
    tid = register(p, neo4j_driver, dc, stem, "2026-12-02T00:00:00Z")
    write_stub(p, {stem: {"write": {"out/work.txt": "work\n"}, "part_complete": ["A"], "stop_hook": True,
                          "exit": 0}})
    _once(p)
    fin = _last_finish(p, tid)
    assert fin["outcome"] == "merged", fin
    assert _task(neo4j_driver, tid)["state"] == "completed"


@pytest.mark.usefixtures("neo4j_available")
def test_a_task_with_no_parts_header_completes_as_before(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path)
    stem = "sel111_noparts"
    add_task(p, stem)
    tid = register(p, neo4j_driver, dc, stem, "2026-12-02T00:00:00Z")
    write_stub(p, {stem: {"write": {"out/work.txt": "work\n"}, "stop_hook": True, "exit": 0}})
    _once(p)
    assert _last_finish(p, tid)["outcome"] == "merged"
    assert _task(neo4j_driver, tid)["state"] == "completed"


@pytest.mark.usefixtures("neo4j_available")
def test_a_part_an_earlier_merged_launch_recorded_counts(tmp_path, neo4j_driver, dc):
    """Round one records A and merges (blocked `parts_not_in_merge` on B); round two, redriven, records B. A counts:
    round one's launch merged. The task completes."""
    p = make_project(tmp_path)
    stem = "sel111_earlier_merged"
    add_task(p, stem, TWO_PARTS)
    tid = register(p, neo4j_driver, dc, stem, "2026-12-02T00:00:00Z")
    write_stub(p, {stem: {"write": {"out/a.txt": "a\n"}, "part_complete": ["A"], "stop_hook": True, "exit": 0,
                          "worktree_name": "e1"}})
    _once(p)
    fin = _last_finish(p, tid)
    assert fin["outcome"] == W.PARTS_NOT_IN_MERGE and fin["parts"]["missing"] == ["B"], fin
    res = run_cli(p, dispatch_group, ["redrive", tid[:8]])
    assert res.exit_code == 0, res.output
    write_stub(p, {stem: {"write": {"out/b.txt": "b\n"}, "part_complete": ["B"], "stop_hook": True, "exit": 0,
                          "worktree_name": "e2", "result_text": "# RESULT, round two\n"}})
    _once(p)
    fin = _last_finish(p, tid)
    assert fin["outcome"] == "merged", fin
    assert fin["parts"]["earlier"] == ["A"] and fin["parts"]["in_launch"] == ["B"], fin.get("parts")
    assert _task(neo4j_driver, tid)["state"] == "completed"


# ============================================================ ADDENDUM 01: the pass lands a dead supervisor's task

def _died(tmp_path, neo4j_driver, dc, monkeypatch, stem, parts_text, recorded):
    import tests.test_sel114_supervisor_lost as L
    monkeypatch.setattr(L, "PARTS", parts_text)
    writes = {"out/a.txt": "a\n", "out/b.txt": "b\n", "out/work.txt": "work\n"}
    orig = L.write_stub

    def stub(p, spec):
        orig(p, {k: {**v, "write": writes, "part_complete": recorded} for k, v in spec.items()})
    monkeypatch.setattr(L, "write_stub", stub)
    try:
        return _died_at_its_merge(tmp_path, neo4j_driver, dc, monkeypatch, stem)
    finally:
        monkeypatch.setattr(L, "write_stub", orig)


@pytest.mark.usefixtures("neo4j_available")
def test_r30_landing_with_a_part_unrecorded_is_blocked_and_the_merge_kept(tmp_path, neo4j_driver, dc, monkeypatch):
    """The dead supervisor's launch recorded only A; the pass lands its branch (`finished_by: pass`). The merging
    launch is the dead one, read by its `child_session_id`, not the pass (which launched nothing): B is missing."""
    w = _died(tmp_path, neo4j_driver, dc, monkeypatch, "sel111_lost_b", TWO_PARTS, ["A"])
    assert _reap(w, neo4j_driver, dc) == []
    fin = _last_finish(w["p"], w["tid"])
    assert fin["finished_by"] == W.FINISHED_BY_PASS, fin
    assert fin["outcome"] == W.PARTS_NOT_IN_MERGE and fin["parts"]["missing"] == ["B"], fin
    assert fin["parts"]["launch_child_session_id"] == w["named"]["child_session_id"]
    task = _task(neo4j_driver, w["tid"])
    assert task["state"] == "blocked" and W.PARTS_NOT_IN_MERGE in task["reason"] and "B" in task["reason"], task
    assert git(w["p"], "show", "main:out/a.txt").stdout == "a\n", "the merge is kept"


@pytest.mark.usefixtures("neo4j_available")
def test_r30_landing_with_every_part_recorded_completes(tmp_path, neo4j_driver, dc, monkeypatch):
    w = _died(tmp_path, neo4j_driver, dc, monkeypatch, "sel111_lost_ab", TWO_PARTS, ["A", "B"])
    assert _reap(w, neo4j_driver, dc) == []
    fin = _last_finish(w["p"], w["tid"])
    assert fin["outcome"] == "merged" and fin["finished_by"] == W.FINISHED_BY_PASS, fin
    assert _task(neo4j_driver, w["tid"])["state"] == "completed"


# ============================================================ the reading itself, on planted records (no Neo4j)

def _ev(kind, ts, **payload):
    return {"event_type": kind, "timestamp": ts, "event_id": f"{kind}-{ts}", "payload": payload}


def test_the_reading_bounds_the_merging_launch_and_counts_an_earlier_part_only_when_its_branch_landed():
    from seldon.core import stations as QS
    tid = "t1"
    events = [
        _ev(D.EVENT_LAUNCHED, "2026-12-01T00:00:00Z", task_id=tid, child_session_id="c1"),
        _ev(QS.EVENT_PART_COMPLETE, "2026-12-01T00:01:00Z", task_id=tid, part="A", branch="worktree-kept"),
        _ev(D.EVENT_FINISHED, "2026-12-01T00:02:00Z", task_id=tid, child_session_id="c1", outcome="session_failed"),
        _ev(D.EVENT_LAUNCHED, "2026-12-01T01:00:00Z", task_id=tid, child_session_id="c2"),
        _ev(QS.EVENT_PART_COMPLETE, "2026-12-01T01:01:00Z", task_id=tid, part="B", branch="worktree-c2"),
        _ev(D.EVENT_LAUNCHED, "2026-12-01T02:00:00Z", task_id=tid, child_session_id="c3"),
        _ev(QS.EVENT_PART_COMPLETE, "2026-12-01T02:01:00Z", task_id=tid, part="A", branch="worktree-c3"),
    ]
    parts = [{"name": "A", "share": 0.5}, {"name": "B", "share": 0.5}]
    out = QS.parts_in_merge(events, tid, "c2", parts, contained=lambda b: False)
    assert out["in_launch"] == ["B"] and out["earlier"] == [] and out["missing"] == ["A"], out
    assert out["launch_child_session_id"] == "c2"
    out = QS.parts_in_merge(events, tid, "c2", parts, contained=lambda b: b == "worktree-kept")
    assert out["earlier"] == ["A"] and out["missing"] == [], out
    # An unidentified merging launch has no Parts of its own: fail closed.
    out = QS.parts_in_merge(events, tid, None, parts, contained=lambda b: False)
    assert out["in_launch"] == [] and out["missing"] == ["A", "B"], out
    # An earlier launch whose finish merged counts without its branch.
    merged = [*events[:2], _ev(D.EVENT_FINISHED, "2026-12-01T00:02:00Z", task_id=tid, child_session_id="c1",
                               outcome="merged", merge={"commit": "abc"}), *events[3:]]
    assert QS.parts_in_merge(merged, tid, "c2", parts, contained=lambda b: False)["missing"] == []
