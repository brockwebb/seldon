"""SEL-295 Part B: an order written while a pass runs is kept by that pass.

On 2026-12-24 a `precedes` edge put CTAI-154 before CTAI-151 at 15:04. The pass then running had read its queue at 15:03,
and at 15:07 it launched CTAI-151: the claim read the task's state again and not what the task waits on. Each case here
evaluates a queue, writes the edge after the pass's premise review (the last step before a claim), and lets the pass go
on. The stand-in for the author of the edge is one act, made once.
"""
from __future__ import annotations

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_lane as LANE_CMD
from seldon.commands.dispatch import dispatch_group
from seldon.core import artifacts as A
from seldon.core import dispatch as D
from seldon.core.events import read_events
from seldon.core.precedence import add_chain
from tests.dispatch_scaffold import NEO4J_DB, add_task, make_project, register, run_cli, write_stub
from tests.test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone import _payloads, _state, dc  # noqa: F401
from tests.test_no_gate_runs_under_the_filing_lock import LANE, PARALLEL
from tests.test_review017_what_changed_during_a_pass_is_read_before_it_acts import _during, _env  # noqa: F401
from tests.test_sel097_writes_edge_dispatch import NONEXCL, RENDEZVOUS_CEILING_S, _wait_settled

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _project(tmp_path, driver, dc, names, extra=None, header="", waits=None):  # noqa: F811
    """Tasks `names`, filed in that order, each of which writes one file of its own. `waits`: `(task, peer)`, a session
    that works until its peer's starts, so its finish writes nothing while the pass evaluates again."""
    p = make_project(tmp_path, dispatch_extra=extra or {})
    for n in names:
        add_task(p, n, header.format(touches=f"out/{n}/") if header else "")
    spec = {n: {"write": {f"out/{n}/x.txt": "x\n"}, "mark": str(tmp_path / "marks.txt")} for n in names}
    if waits:
        spec[waits[0]]["rendezvous"] = {"peers": [waits[1]], "ceiling_s": RENDEZVOUS_CEILING_S}
    write_stub(p, spec)
    return p, [register(p, driver, dc, n, f"2026-12-24T00:00:0{i}Z") for i, n in enumerate(names)]


def _order(p, driver, dc, before, after, kind=None):  # noqa: F811
    add_chain(project_dir=p, driver=driver, database=NEO4J_DB, domain_config=dc, task_ids=[before, after], kind=kind)


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _launched(p) -> list:
    return [e["payload"]["task_id"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]


def _held_lines(out: str, tid: str) -> list:
    return [ln for ln in out.splitlines() if ln.startswith(f"not claimed: {tid[:8]}")]


@pytest.mark.parametrize("mode", ["serial", "parallel"])
def test_the_task_put_first_is_launched_by_the_same_pass(tmp_path, neo4j_driver, dc, monkeypatch, mode):  # noqa: F811
    extra = {**PARALLEL, "max_parallel": 2} if mode == "parallel" else {}
    p, (a, b) = _project(tmp_path, neo4j_driver, dc, ["a", "b"], extra)       # both exclusive: one at a time
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, b, a))
    out = _once(p)
    assert _launched(p) == [b], out
    assert _state(neo4j_driver, a) == "proposed" and _payloads(p, D.EVENT_REFUSED, a) == [], out
    (line,) = _held_lines(out, a)
    assert b[:8] in line and "proposed" in line, line


def test_a_slot_the_new_order_frees_is_filled_beside_what_launched(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p, (a, b, c) = _project(tmp_path, neo4j_driver, dc, ["a", "b", "c"], {**PARALLEL, "max_parallel": 2}, NONEXCL,
                            waits=("b", "c"))
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, c, a))
    out = _once(p)
    assert sorted(_launched(p)) == sorted([b, c]) and len(_held_lines(out, a)) == 1, out
    _wait_settled(p, neo4j_driver, ["b", "c"])


@pytest.mark.parametrize("mode", ["serial", "parallel"])
def test_a_pass_with_nothing_else_to_launch_ends(tmp_path, neo4j_driver, dc, monkeypatch, mode):  # noqa: F811
    """The task put first cannot launch itself (no pass launches a task with no file): one line, and the pass ends."""
    p, (a,) = _project(tmp_path, neo4j_driver, dc, ["a"], PARALLEL if mode == "parallel" else {})
    b = A.create_artifact(project_dir=p, driver=neo4j_driver, database=NEO4J_DB, domain_config=dc,
                          artifact_type="ResearchTask", properties={"name": "by hand", "description": "by hand"},
                          actor="desktop", authority="accepted")
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, b, a))
    out = _once(p)
    assert _launched(p) == [] and len(_held_lines(out, a)) == 1, out
    assert _state(neo4j_driver, a) == "proposed"
    assert D.read_last_pass(p, D.load_dispatch_config(p))["outcome"] == "nothing_eligible"


def test_an_edge_that_does_not_order_holds_nothing(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    """AD-034-R48: c2 does not wait on a `writes` predecessor, so neither does the claim."""
    p, (a, b) = _project(tmp_path, neo4j_driver, dc, ["a", "b"])
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, b, a, "writes"))
    out = _once(p)
    assert _launched(p) == [a] and _held_lines(out, a) == [], out


def test_a_check_in_put_behind_another_task_is_not_launched_and_the_pass_goes_on(
        tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p, (lane, build) = _project(tmp_path, neo4j_driver, dc, ["OODA-1", "b"], LANE)
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, build, lane))
    out = _once(p)
    assert _launched(p) == [build] and len(_held_lines(out, lane)) == 1, out


def test_a_build_beside_a_check_in_keeps_the_new_order_too(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    p, (lane, a, b) = _project(tmp_path, neo4j_driver, dc, ["OODA-1", "a", "b"], LANE, waits=("OODA-1", "b"))
    _during(monkeypatch, LANE_CMD, "launch", lambda: _during(
        monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, b, a)))
    out = _once(p)
    assert _launched(p) == [lane, b] and len(_held_lines(out, a)) == 1, out
    _wait_settled(p, neo4j_driver, ["OODA-1"])


def test_the_lanes_look_does_not_say_it_launched_what_it_held(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    from seldon.config import load_project_config
    p, (lane, build) = _project(tmp_path, neo4j_driver, dc, ["OODA-1", "b"], LANE)
    _during(monkeypatch, S, "review_launches", lambda: _order(p, neo4j_driver, dc, build, lane))
    monkeypatch.setattr(D, "mark_phase", lambda *a, **k: None)
    lease = type("Lease", (), {"path": p / ".seldon" / "dispatch.lock"})()
    got = LANE_CMD.launch_beside(p, load_project_config(p), neo4j_driver, NEO4J_DB, dc, None,
                                 D.load_dispatch_config(p), lease, "holder")
    assert got == {"launched": None, "why": S.HELD_BY_ORDER} and _launched(p) == []
