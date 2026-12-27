"""SEL-343 (DN-006 ADDENDUM 10; factory filings 8d5a7a97, daedf226, 3131b993): the last-pass record says which ready
tasks waited, on what, and since when.

A pass that deferred a ready task printed `waits (<reason>) on <id8s>` to a log that is rotated away, and printed
nothing when the holder was a lane task already running (its row fails c6 before the plan, so it was never in the
plan's deferrals). Every pass here is a real `seldon dispatch once` against a scratch repository and the per-process
test database, with the stub `claude`. Zero model calls.
"""
from __future__ import annotations

import json
import time

import pytest

from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import portfolio as PF
from seldon.core import qc
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    NEO4J_DB, RENDEZVOUS_CEILING_S, RESEARCH_YAML, add_task, make_project, register, run_cli, wait_settled,
    write_stub,
)

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

PARALLEL = {"max_parallel": 2, "gate_command": "test ! -e RED", "resources": {"neo4j": {"paths": []}},
            "gate_timeout_s": 60}
LANE = {"name_pattern": r"^OODA-\d+", "slots": 1, "writes": ["notes/**"], "merge_wait_s": 120}
KEYS = {"task_id", "source_file", "reason", "with", "overlap", "since"}


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _setup(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)
    # AD-037-R9's opt-in stands in here (its hold is `tests/test_dispatch_parallel_held.py`).
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


def _once(p, *args) -> str:
    res = run_cli(p, S.dispatch_group, ["once", *args])
    assert res.exit_code == 0, res.output
    return res.output


def _last(p) -> dict:
    return D.read_last_pass(p, D.load_dispatch_config(p))


def _waits(p) -> dict:
    return {w["task_id"]: w for w in _last(p)["deferred"]}


def _touches(path: str) -> str:
    return f"**Exclusive:** no\n**Touches:** {path}\n"


def _held_until(marks, **spec) -> dict:
    """A stub session that runs until the test releases it (`_release`)."""
    return {**spec, "mark": str(marks), "rendezvous": {"peers": ["checked"], "ceiling_s": RENDEZVOUS_CEILING_S}}


def _release(marks) -> None:
    with open(marks, "a") as fh:
        fh.write(f"checked start {time.time()}\n")


def _claimed_elsewhere(driver, task_id: str) -> None:
    """An in-place claim this pass cannot prove dead: made on another host (`inplace_holder_gone`)."""
    with driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (t:ResearchTask {artifact_id: $id}) SET t.state = 'in_progress', "
              "t.claimed_by = 'dispatcher:another-host:4242', t.claimed_at = '2026-12-27T00:00:00Z'",
              id=task_id).consume()


# =========================================================================================== the plan's deferrals

def test_every_deferral_is_in_the_record_with_its_holders_paths_and_first_seen(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    marks = tmp_path / "marks.txt"
    for stem, extra in (("run", _touches("out/shared/")), ("shares", _touches("out/shared/x.txt")),
                        ("second", _touches("out/second/")), ("slot", _touches("out/slot/")), ("alone", ""),
                        ("behind", _touches("out/behind/"))):
        add_task(p, stem, extra)
    write_stub(p, {"run": _held_until(marks), "second": _held_until(marks)})
    t = {}

    def reg(n, stem):
        t[stem] = register(p, neo4j_driver, dc, stem, f"2026-12-27T00:00:0{n}Z")
    reg(1, "run")
    _once(p)
    assert _last(p)["deferred"] == [] and _last(p)["deferred_at"]
    for n, stem in enumerate(("shares", "second", "slot", "alone", "behind"), 2):
        reg(n, stem)
    try:
        out = _once(p)
        first = _last(p)
        _once(p)
        again = _last(p)
    finally:
        _release(marks)

    assert first["outcome"] == "launched", out
    got = {w["task_id"]: (w["reason"], w["with"], w["overlap"]) for w in first["deferred"]}
    assert set(got) == {t["shares"], t["slot"], t["alone"], t["behind"]}, first
    reason, holders, overlap = got[t["shares"]]
    assert (reason, holders) == ("overlap", [t["run"]]) and "out/shared/x.txt" in " ".join(overlap)
    assert got[t["slot"]] == ("max_parallel", [t["run"], t["second"]], [])
    assert got[t["alone"]][0] == "exclusive_waits" and t["run"] in got[t["alone"]][1]
    assert got[t["behind"]] == ("exclusive", [t["alone"]], [])
    assert all(set(w) == KEYS for w in first["deferred"])
    assert _waits(p)[t["slot"]]["source_file"] == "cc_tasks/slot.md"
    # The same waits on the next pass keep the time each was first seen; the plan's own time moves.
    assert {w["task_id"]: w["since"] for w in again["deferred"]} == \
        {w["task_id"]: w["since"] for w in first["deferred"]}
    assert again["deferred_at"] > first["deferred_at"] and again["outcome"] == "nothing_launched"

    wait_settled(p, neo4j_driver, ["run", "second"])
    _once(p)                        # `shares` and `slot` launch: their entries are gone, the others keep their time
    now = _waits(p)
    assert set(now) == {t["alone"], t["behind"]}
    assert now[t["alone"]]["since"] == _by(first, t["alone"])["since"]
    wait_settled(p, neo4j_driver, ["shares", "slot"])
    # An exclusive task runs inside its pass, for hours: the record that stands meanwhile names who waits behind it.
    out = _once(p)
    last = _last(p)
    assert last["outcome"] == "launched", out
    assert [(w["task_id"], w["reason"], w["with"]) for w in last["deferred"]] == \
        [(t["behind"], "exclusive", [t["alone"]])]


def _by(body: dict, task_id: str) -> dict:
    return next(w for w in body["deferred"] if w["task_id"] == task_id)


def test_a_wait_for_another_reason_is_a_new_wait():
    """`since` belongs to one reason: a holder that changes keeps it, a reason that changes starts it again."""
    row = {"task_id": "t1", "source_file": "cc_tasks/t.md", "candidate": True, "failed": ["c6"],
           "criteria": {"c6": {"ok": False, "deferred": {"reason": "overlap", "with": ["b"], "overlap": ["x"]}}}}
    waits = D.concurrency_waits([row])
    before = [{**waits[0], "with": ["a"], "since": "2026-12-27T01:00:00Z"}]
    assert D.waits_since(waits, before, "2026-12-27T02:00:00Z")[0]["since"] == "2026-12-27T01:00:00Z"
    before[0]["reason"] = "exclusive"
    assert D.waits_since(waits, before, "2026-12-27T02:00:00Z")[0]["since"] == "2026-12-27T02:00:00Z"


def test_a_task_with_a_defect_of_its_own_is_refused_and_not_listed_as_waiting():
    row = {"task_id": "t1", "source_file": "f", "candidate": True, "failed": ["c4", "c6"],
           "criteria": {"c4": {"ok": False, "declared_tokens": 9}, "c6": {"ok": False, "reason": "lane_slots",
                                                                       "lane": True, "lane_running": ["b"]}}}
    assert D.concurrency_waits([row]) == []


# ============================================================================== the lane, and an in-place claim

@pytest.mark.parametrize("parallel", [True, False], ids=["parallel", "serial"])
def test_a_lane_task_behind_a_running_lane_task_gets_its_line_once_and_its_entry(
        tmp_path, neo4j_driver, dc, parallel):
    # The store is not tracked here: a running session's lines would make a serial pass's tree dirty (c7).
    p = make_project(tmp_path, track_store=False, dispatch_extra={
        **(PARALLEL if parallel else {"poll_interval_s": 1}), "coordination_lane": dict(LANE)})
    marks = tmp_path / "marks.txt"
    add_task(p, "OODA-1")
    add_task(p, "OODA-2")
    write_stub(p, {"OODA-1": _held_until(marks), "OODA-2": {}})
    t1 = register(p, neo4j_driver, dc, "OODA-1", "2026-12-27T00:00:01Z")
    _once(p)
    t2 = register(p, neo4j_driver, dc, "OODA-2", "2026-12-27T00:00:02Z")
    try:
        out = _once(p)
        last = _last(p)
    finally:
        _release(marks)
    line = f"  {t2[:8]} waits (lane_slots) on {t1[:8]}  cc_tasks/OODA-2.md"
    assert out.splitlines().count(line) == 1, out
    assert last["outcome"] == "nothing_eligible"
    entry = _by(last, t2)
    assert (entry["reason"], entry["with"], entry["overlap"]) == ("lane_slots", [t1], [])
    wait_settled(p, neo4j_driver, ["OODA-1"])


def test_a_lane_task_deferred_in_the_pass_that_launches_its_holder_is_named_once(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path, dispatch_extra={**PARALLEL, "coordination_lane": dict(LANE)})
    add_task(p, "OODA-1")
    add_task(p, "OODA-2")
    write_stub(p, {"OODA-1": {}, "OODA-2": {}})
    t1 = register(p, neo4j_driver, dc, "OODA-1", "2026-12-27T00:00:01Z")
    t2 = register(p, neo4j_driver, dc, "OODA-2", "2026-12-27T00:00:02Z")
    out = _once(p)
    assert out.count(f"{t2[:8]} waits (lane_slots) on {t1[:8]}") == 1, out
    assert _waits(p)[t2]["with"] == [t1]
    wait_settled(p, neo4j_driver, ["OODA-1"])


@pytest.mark.parametrize("parallel", [True, False], ids=["parallel", "serial"])
def test_a_task_behind_an_in_place_claim_is_named_with_the_claim(tmp_path, neo4j_driver, dc, parallel):
    p = make_project(tmp_path, track_store=False, dispatch_extra=PARALLEL if parallel else None)
    add_task(p, "holder")
    add_task(p, "waiter", _touches("out/w/"))
    th = register(p, neo4j_driver, dc, "holder", "2026-12-27T00:00:01Z")
    tw = register(p, neo4j_driver, dc, "waiter", "2026-12-27T00:00:02Z")
    _claimed_elsewhere(neo4j_driver, th)
    out = _once(p)
    assert out.count(f"  {tw[:8]} waits (in_place_claim) on {th[:8]}  cc_tasks/waiter.md") == 1, out
    entry = _by(_last(p), tw)
    assert (entry["reason"], entry["with"]) == ("in_place_claim", [th])
    assert _last(p)["claim_in_flight"] is True


@pytest.mark.parametrize("parallel", [True, False], ids=["parallel", "serial"])
def test_a_claim_no_pass_can_judge_rings_once_and_clears(tmp_path, neo4j_driver, dc, parallel):
    """The one wait nothing ends: every later pass finds the claim and may not reap it (`inplace_holder_gone`)."""
    p = make_project(tmp_path, track_store=False, dispatch_extra=PARALLEL if parallel else None)
    add_task(p, "holder")
    th = register(p, neo4j_driver, dc, "holder", "2026-12-27T00:00:01Z")
    _claimed_elsewhere(neo4j_driver, th)

    def stuck():
        return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_STUCK]
    for _ in range(D.STUCK_AFTER_PASSES_DEFAULT - 1):
        _once(p)
    assert stuck() == []
    out = _once(p) + _once(p)
    assert [(s["criterion"], s["claimed_task"], s["holder"]) for s in stuck()] == \
        [("in_place_claim", th, "dispatcher:another-host:4242")], out
    with neo4j_driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (t:ResearchTask {artifact_id: $id}) SET t.state = 'completed'", id=th).consume()
    _once(p)
    assert D.standing_key("in_place_claim") not in D.read_stuck_state(p, D.load_dispatch_config(p))


# ================================================================================================ the serial slot

def test_the_serial_pass_records_who_waits_for_its_one_slot(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path)
    add_task(p, "a")
    add_task(p, "b")
    write_stub(p, {"a": {"complete": True}, "b": {"complete": True}})
    ta = register(p, neo4j_driver, dc, "a", "2026-12-27T00:00:01Z")
    tb = register(p, neo4j_driver, dc, "b", "2026-12-27T00:00:02Z")
    _once(p)
    assert [(w["task_id"], w["reason"], w["with"]) for w in _last(p)["deferred"]] == [(tb, "max_parallel", [ta])]
    _once(p)
    assert _last(p)["deferred"] == []


# ============================================================================ passes that plan nothing, or write nothing

def test_a_pass_that_ends_before_it_plans_keeps_the_last_plans_waits(tmp_path, neo4j_driver, dc, monkeypatch):
    p = make_project(tmp_path, track_store=False, dispatch_extra=PARALLEL)
    add_task(p, "holder")
    add_task(p, "waiter", _touches("out/w/"))
    th = register(p, neo4j_driver, dc, "holder", "2026-12-27T00:00:01Z")
    register(p, neo4j_driver, dc, "waiter", "2026-12-27T00:00:02Z")
    _claimed_elsewhere(neo4j_driver, th)
    _once(p)
    before = _last(p)
    assert before["deferred"]

    def kept(outcome):
        last = _last(p)
        assert last["outcome"] == outcome, last
        assert last["deferred"] == before["deferred"] and last["deferred_at"] == before["deferred_at"]
        return last

    stop = D.config_path(p, D.load_dispatch_config(p)["stop_file"])
    stop.write_text("")
    _once(p)
    kept("stopped")
    stop.unlink()
    # A pass that evaluated the queue and was then refused as a whole made no plan it acted on.
    with neo4j_driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (t:ResearchTask {artifact_id: $id}) SET t.state = 'completed'", id=th).consume()
    monkeypatch.setattr(S, "_launch_gates", lambda *a, **k: False)
    _once(p)
    assert kept("refused")["at"] > before["at"]


def test_a_dry_run_writes_nothing_and_a_wait_is_no_event(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path, track_store=False, dispatch_extra=PARALLEL)
    add_task(p, "holder")
    add_task(p, "waiter", _touches("out/w/"))
    th = register(p, neo4j_driver, dc, "holder", "2026-12-27T00:00:01Z")
    register(p, neo4j_driver, dc, "waiter", "2026-12-27T00:00:02Z")
    _claimed_elsewhere(neo4j_driver, th)
    _once(p, "--dry-run")
    assert _last(p) is None
    _once(p)
    path = D.last_pass_path(p, D.load_dispatch_config(p))
    written, events = path.read_bytes(), len(read_events(p))
    _once(p, "--dry-run")
    assert path.read_bytes() == written
    _once(p)
    assert len(read_events(p)) == events, "DN-006 decision 7: a standing wait writes no event"


# ==================================================================================================== the brief

def _brief_cell(last: dict) -> str:
    return PF._pass_text({"dispatch": {"last_pass": PF.last_pass_reading(last)}})


def test_the_brief_counts_the_waiting_beside_the_refused():
    last = {"at": "2026-12-27T10:00:00.5Z", "candidates": 4, "refused": [{}], "lines": [],
            "deferred_at": "2026-12-27T10:00:01Z", "deferred": [{"task_id": "a"}, {"task_id": "b"}],
            "premise_waits": {"c": {}}}
    assert _brief_cell(last) == "2026-12-27T10:00Z 4 cand, 1 refused, 3 waiting"
    # A pass refused after its evaluation kept an earlier plan's waits: the count says whose it is.
    assert _brief_cell({**last, "deferred_at": "2026-12-27T08:15:00Z"}).endswith("3 waiting (as of 2026-12-27T08:15Z)")
    # A record written by a release without the field says nothing about waits.
    old = {k: v for k, v in last.items() if k not in ("deferred", "deferred_at")}
    assert _brief_cell(old) == "2026-12-27T10:00Z 4 cand, 1 refused"


# ================================================================= 8d5a7a97 ask 2: a file the dispatcher cannot run

def test_a_registered_task_whose_file_cannot_run_is_a_stuck_streak(tmp_path, neo4j_driver, dc):
    """SEL-003 was refused `no_header` 909 passes running with no `dispatch_stuck`. A file that passed registration can
    still come to this: a header list or a model lock changes after it, or the file was registered before the project
    had a dispatcher."""
    p = make_project(tmp_path)
    (p / "cc_tasks" / "bare.md").write_text("# bare\n\nNo headers.\n")
    from tests.dispatch_scaffold import git
    git(p, "add", "-A")
    git(p, "commit", "-qm", "a task file with no headers")
    tid = register(p, neo4j_driver, dc, "bare", "2026-12-27T00:00:01Z")
    outs = [_once(p) for _ in range(D.STUCK_AFTER_PASSES_DEFAULT + 1)]
    stuck = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_STUCK]
    assert [(s["task_id"], s["criterion"]) for s in stuck] == [(tid, "no_header")], outs
    said = "\n".join(outs)
    assert "refused as no_header" in said and "dirty: (none)" not in said
    state = D.read_stuck_state(p, D.load_dispatch_config(p))
    assert state[tid]["criterion"] == "no_header", json.dumps(state)


@pytest.mark.parametrize("reason", ["filing", "future", "dispatch_hand", "no_source_file"])
def test_what_is_no_candidate_by_intent_is_never_stuck(reason):
    row = {"task_id": "t", "candidate": False, "not_a_candidate_reason": reason, "source_file": None}
    assert S._stuck_refusals([row]) == {}
