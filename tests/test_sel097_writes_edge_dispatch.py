"""SEL-097 Part B: a `writes` pair is held apart but not ordered, and the merge records whether the two met.

AD-034-R48: a `writes` edge is Bernstein's output dependence. The planner never runs its two tasks at once, either
may go first, and the successor's c2 does not wait for the predecessor's completion. `reads` and `order` (and an edge
with no kind) keep AD-029's finish-to-start. The successor's merge records `edge_writes_met`: whether the two tasks'
measured write sets (non-union paths) met.

Planted controls (AD-038-R45), each a real `seldon dispatch once` on the scaffold of `test_dispatch_parallel.py`
(a scratch repository, the stub `claude`, real detached supervisors and real git, zero model calls):

* a `writes` pair whose two tasks are declared disjoint and would otherwise launch together runs one at a time;
* the successor of a `writes` edge, queued first, launches first, and its predecessor waits on it while it runs;
* an edge with no kind holds its successor on c2, exactly as before R48.

The planner and c2 are also tried directly, as pure functions. The serial transcript
(`tests/fixtures/dispatch_serial_transcript.txt`, `tests/test_dispatch_serial_transcript.py`) is not touched: its
tasks have no edge, so its every line is the line it was.
"""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import edge_writes as EW
from seldon.core.events import read_events
from seldon.core.precedence import add_chain
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, write_stub,
)

PARALLEL = {"max_parallel": 3, "gate_command": "test ! -e RED",
            "resources": {"neo4j": {"paths": []}}, "merge_lock_timeout_s": 60, "gate_timeout_s": 60}
NONEXCL = "**Exclusive:** no\n**Touches:** {touches}\n"
#: How long a stub held by a rendezvous waits for this test's release before going on (the scaffold's `rendezvous`).
RENDEZVOUS_CEILING_S = 60
#: How long a test waits for its tasks to settle (leave `in_progress`, release their leases).
#: SEL-309: a ceiling, not a window (a met wait returns at once). It was 90 s, and SEL-309's stop gate failed on it with
#: both tasks merged and completed, at a one-minute load of about 100 on 10 cores; 300 s is over three times that.
SETTLE_S = 300


# ════════════════════════════════════════════════════════════════════════ the planner, pure

def _row(tid, writes_with=(), exclusive=False, lane=False):
    return {"task_id": tid, "concurrency": {"exclusive": exclusive, "paths": [f"out/{tid}/"], "resources": []},
            "writes_with": list(writes_with), "lane": lane}


def test_planner_a_writes_pair_never_launches_together_and_the_first_in_fifo_goes():
    plan = D.plan_launches([_row("a", ["b"]), _row("b", ["a"])], [], 3, {})
    assert plan["launch"] == ["a"]
    assert plan["deferred"]["b"] == {"reason": D.DEFERRED_WRITES_EDGE, "with": ["a"], "overlap": []}


def test_planner_either_may_go_first():
    plan = D.plan_launches([_row("b", ["a"]), _row("a", ["b"])], [], 3, {})
    assert plan["launch"] == ["b"] and plan["deferred"]["a"]["reason"] == D.DEFERRED_WRITES_EDGE


@pytest.mark.parametrize("running", ["a", "b"])
def test_planner_a_running_partner_holds_the_other_back_in_either_direction(running):
    other = "b" if running == "a" else "a"
    plan = D.plan_launches([_row(other, [running])], [_row(running, [other])], 3, {})
    assert plan["launch"] == [] and plan["deferred"][other]["with"] == [running]


def test_planner_without_the_edge_the_same_two_launch_together():
    """The control's control: what holds the pair apart is the edge, not their declarations or the slots."""
    plan = D.plan_launches([_row("a"), _row("b")], [], 3, {})
    assert plan["launch"] == ["a", "b"] and plan["deferred"] == {}


def test_planner_a_waiting_partner_holds_nothing_back():
    """`c` is not in the pair: it launches beside `a` while `b` waits on `a`."""
    plan = D.plan_launches([_row("a", ["b"]), _row("b", ["a"]), _row("c")], [], 3, {})
    assert plan["launch"] == ["a", "c"] and list(plan["deferred"]) == ["b"]


def test_planner_a_lane_slot_cannot_run_a_pair_together():
    lane = {"slots": 2, "writes": ["docs/lane/"]}
    plan = D.plan_launches([_row("a", ["b"], lane=True), _row("b", ["a"], lane=True)], [], 3, {}, lane=lane)
    assert plan["launch"] == ["a"] and plan["deferred"]["b"]["reason"] == D.DEFERRED_WRITES_EDGE


# ════════════════════════════════════════════════════════════════════════ c2, pure

@pytest.mark.parametrize("kind,waits", [("writes", False), ("reads", True), ("order", True), (None, True)])
def test_c2_skips_only_a_writes_edge(kind, waits):
    pred = {"artifact_id": "p" * 36, "state": "proposed", "kind": kind}
    c2 = D.c2_criterion([pred])
    assert c2["ok"] is (not waits)
    assert bool(c2["unsatisfied"]) is waits
    assert ("writes_not_waited" in c2) is (kind == "writes")


def test_c2_for_a_task_with_no_writes_edge_records_what_it_did_before():
    """The serial transcript's criteria vectors depend on this: no new key unless a `writes` edge is there."""
    done = {"artifact_id": "d" * 36, "state": "completed"}
    assert D.c2_criterion([done]) == {"predecessors": 1, "unsatisfied": [], "ok": True}
    assert D.c2_criterion([]) == {"predecessors": 0, "unsatisfied": [], "ok": True}


# ════════════════════════════════════════════════════════════════════════ the merge record, pure

def test_met_compares_non_union_paths_and_says_why_a_side_is_unmeasured():
    rows = [
        {"from_id": "a", "to_id": "m", "kind": "writes", "other_id": "a",
         "other": {"paths": ["out/shared.txt", "ledger.jsonl", "out/a.txt"], "source": EW.SOURCE_FAST_FORWARD,
                   "why": None}},
        {"from_id": "m", "to_id": "c", "kind": "order", "other_id": "c",
         "other": {"paths": ["ledger.jsonl", "out/c.txt"], "source": EW.SOURCE_KEPT_BRANCH, "why": None}},
        {"from_id": "m", "to_id": "d", "kind": "reads", "other_id": "d",
         "other": {"paths": None, "source": EW.SOURCE_UNMEASURED, "why": "no dispatch_finished"}},
    ]
    union = lambda paths: [x for x in paths if x.endswith(".jsonl")]   # noqa: E731
    out = EW.met(rows, ["out/shared.txt", "ledger.jsonl", "out/m.txt"], union)
    assert [r["met"] for r in out] == [True, False, None]
    assert out[0]["common"] == ["out/shared.txt"]
    assert out[1]["common"] == [], "two appends to a union ledger have not met"
    assert out[2]["why"] == "no dispatch_finished" and out[2]["other_source"] == EW.SOURCE_UNMEASURED


# ════════════════════════════════════════════════════════════════════════ planted controls, real passes

pytestmark_db = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _parallel_opted_in(monkeypatch):
    """The planner's `writes` hold is under test here, not AD-037-R9's hold on parallel dispatch: this stands in for
    an accepted opt-in record naming the scaffold project, as `tests/test_dispatch_parallel.py` does. No project's
    `max_parallel` is changed (AD-034-R49; the task's What NOT to do)."""
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _settled(p, driver, names):
    states = task_states(driver)
    leases = D.worktree_leases(p, {"lease_dir": ".seldon/leases"})
    return all(states.get(n) not in ("in_progress", None) for n in names) and not any(x["held"] for x in leases)


def _wait_settled(p, driver, names):
    deadline = time.monotonic() + SETTLE_S
    while time.monotonic() < deadline:
        if _settled(p, driver, names):
            return
        time.sleep(0.25)
    logs = {n: (p / "logs" / "dispatch" / f"{n}.supervisor.log") for n in names}
    raise AssertionError(f"not settled after {SETTLE_S} s: {task_states(driver)}\n"
                         + "\n".join(f"--- {n}\n{f.read_text() if f.exists() else '(none)'}" for n, f in logs.items()))


def _marks(path: Path) -> dict:
    out = {}
    for line in path.read_text().splitlines():
        stem, what, t = line.split()
        out.setdefault(stem, {})[what] = float(t)
    return out


def _edge(p, driver, dc, before, after, kind):
    add_chain(project_dir=p, driver=driver, database=NEO4J_DB, domain_config=dc, task_ids=[before, after], kind=kind)


def _finish(p, task_id):
    return [e["payload"] for e in read_events(p)
            if e["event_type"] == D.EVENT_FINISHED and e["payload"].get("task_id") == task_id][-1]


@pytestmark_db
def test_a_writes_pair_declared_disjoint_never_runs_at_once_and_the_merge_records_the_meet(
        tmp_path, neo4j_driver, clean_test_db, dc):
    """Planted: `a` and `b` declare disjoint Touches, so without the edge one pass launches both (the scaffold's
    `test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge`). With `a -writes-> b` one waits."""
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    marks = tmp_path / "marks.txt"
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    # Both write one path the edge is about; the merge record says they met.
    write_stub(p, {"a": {"write": {"out/a/x.txt": "a\n", "shared.txt": "a\n"}, "mark": str(marks)},
                   "b": {"write": {"out/b/x.txt": "b\n", "shared.txt": "b\n"}, "mark": str(marks)}})
    ta = register(p, neo4j_driver, dc, "a", "2026-12-02T00:00:01Z")
    tb = register(p, neo4j_driver, dc, "b", "2026-12-02T00:00:02Z")
    _edge(p, neo4j_driver, dc, ta, tb, "writes")

    out = _once(p)
    assert out.count("launching") == 1 and f"launching {ta[:8]}" in out, out
    assert f"{tb[:8]} waits ({D.DEFERRED_WRITES_EDGE}) on {ta[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a"])
    assert task_states(neo4j_driver)["b"] == "proposed"

    out = _once(p)
    assert f"launching {tb[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a", "b"])
    m = _marks(marks)
    assert m["a"]["end"] <= m["b"]["start"], m
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}

    # The merge record (R48's audit): at a's merge b had not run; at b's merge both write sets are measured.
    rec_a = _finish(p, ta)["merge"][EW.RECORD_KEY]
    assert rec_a == [{"from_id": ta, "to_id": tb, "kind": "writes", "other_source": EW.SOURCE_UNMEASURED,
                      "met": None, "why": "no dispatch_finished"}]
    rec_b = _finish(p, tb)["merge"][EW.RECORD_KEY]
    assert len(rec_b) == 1 and rec_b[0]["other_source"] == EW.SOURCE_FAST_FORWARD
    assert rec_b[0]["met"] is True and rec_b[0]["common"] == ["shared.txt"]
    assert rec_b[0]["kind"] == "writes" and (rec_b[0]["from_id"], rec_b[0]["to_id"]) == (ta, tb)


@pytestmark_db
def test_the_successor_of_a_writes_edge_may_go_first_and_holds_its_predecessor_while_it_runs(
        tmp_path, neo4j_driver, clean_test_db, dc):
    """Planted: `b` is queued first and is the edge's successor. Its c2 does not wait on `a`, so it launches; `a`
    then waits on the RUNNING `b` (read through the edge from `a`'s side, since `b` is no longer a row)."""
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    marks = tmp_path / "marks.txt"
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    write_stub(p, {"a": {"write": {"out/a/x.txt": "a\n"}, "mark": str(marks)},
                   "b": {"write": {"out/b/x.txt": "b\n"}, "mark": str(marks),
                         "rendezvous": {"peers": ["checked"], "ceiling_s": RENDEZVOUS_CEILING_S}}})
    tb = register(p, neo4j_driver, dc, "b", "2026-12-02T00:00:01Z")
    ta = register(p, neo4j_driver, dc, "a", "2026-12-02T00:00:02Z")
    _edge(p, neo4j_driver, dc, ta, tb, "writes")

    out = _once(p)
    assert f"launching {tb[:8]}" in out and out.count("launching") == 1, out
    assert f"{ta[:8]} waits ({D.DEFERRED_WRITES_EDGE}) on {tb[:8]}" in out, out
    try:
        out = _once(p)   # b still runs, held by the rendezvous: a waits on it
    finally:
        with open(marks, "a") as fh:
            fh.write(f"checked start {time.time()}\n")
    assert "launching" not in out, out
    assert f"{ta[:8]} waits ({D.DEFERRED_WRITES_EDGE}) on {tb[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["b"])

    out = _once(p)
    assert f"launching {ta[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a", "b"])
    m = _marks(marks)
    assert m["b"]["end"] <= m["a"]["start"], m
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}
    launched = {e["payload"]["task_id"]: e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED}
    c2 = launched[tb]["criteria"]["c2"]
    assert c2["ok"] and c2["unsatisfied"] == [] and c2["writes_not_waited"] == [{"id": ta, "state": "proposed"}]


@pytestmark_db
@pytest.mark.parametrize("kind", [None, "order", "reads"])
def test_an_unkinded_order_or_reads_edge_holds_its_successor_on_c2_as_before(
        tmp_path, neo4j_driver, clean_test_db, dc, kind):
    """Planted: the same layout as the test above, with no kind (every edge before R48), `order` or `reads`. `b` is
    queued first but waits on c2 until `a` completes; nothing waits as `writes_edge`."""
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    marks = tmp_path / "marks.txt"
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    write_stub(p, {"a": {"write": {"out/a/x.txt": "a\n"}, "mark": str(marks)},
                   "b": {"write": {"out/b/x.txt": "b\n"}, "mark": str(marks)}})
    tb = register(p, neo4j_driver, dc, "b", "2026-12-02T00:00:01Z")
    ta = register(p, neo4j_driver, dc, "a", "2026-12-02T00:00:02Z")
    _edge(p, neo4j_driver, dc, ta, tb, kind)

    out = _once(p)
    assert out.count("launching") == 1 and f"launching {ta[:8]}" in out, out
    assert D.DEFERRED_WRITES_EDGE not in out, out
    _wait_settled(p, neo4j_driver, ["a"])
    assert task_states(neo4j_driver)["b"] == "proposed"
    out = _once(p)
    assert f"launching {tb[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a", "b"])
    m = _marks(marks)
    assert m["a"]["end"] <= m["b"]["start"], m
    launched = {e["payload"]["task_id"]: e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED}
    assert launched[tb]["criteria"]["c2"] == {"predecessors": 1, "unsatisfied": [], "ok": True}
    assert "writes_with" not in launched[tb] and "writes_with" not in launched[ta]
