"""SEL-132: a Stop gate that deferred its full tier to the merge round is not merge evidence (AD-034-R26 as ruled by the
coordinator on SEL-125's question 3), and a superseded return task is not a return (AD-036-R17).

`cc_tasks/2026-12-04_SEL-132_a_stop_gate_that_deferred_its_full_tier_is_not_merge_evidence_and_four_held_tasks_complete_on_a_full_gate.md`.

The incident: SEL-112's Stop gate (`stop_gate` event 1d46f5d1) planned a full gate and recorded it
`gate: {tier: full, deferred: merge_round}`; the merge round then accepted that same Stop gate's passing checks as R26
evidence and merged on them, so no full gate ever ran, and R41 (only a full gate completes a held task) refused the
completion. SEL-113, SEL-115 and SEL-116 merged the same way. Now:

* `gate_evidence` given the Stop gate's record that deferred a full tier returns only evidence `full_pass_evidence`
  admits; the Stop gate's checks are not it.
* The merge round runs the deferred gate in full (`gate_plan.plan(full=True)`) and merges on its `gate_run`, or blocks.
* A Stop gate that deferred nothing is read as before.
* `returns.find_return` skips a return task the consumer's graph records `superseded` (factory FAC-241 and FAC-243,
  re-filed as FAC-241R and FAC-243R), so `return_unfiled: 2 files return this task` no longer refuses.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import returns as RT
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub
from tests.testdb import TEST_DATABASE

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

DEFERRED = {"tier": GP.TIER_FULL, "reason": "requested: **Gate:** full",
            "deferred": "merge_round"}   # as `dispatch_stations._stop_gate_plan` records it (SEL-293: the one cause)


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


def _reading(event_id: str) -> dict:
    """What `_gate_reading` returned for SEL-112: a pass with one evidential check, naming its `stop_gate` event."""
    return {"passed": True, "verdict": "pass", "runs": 1, "event_id": event_id, "checks_run": 1,
            "checks_evidential": 1, "why": None}


# ======================================================================== gate_evidence, read alone (no Neo4j)

def test_a_stop_gate_that_deferred_its_full_tier_is_not_merge_evidence():
    finish = {"stop_gate": _reading("sg-1")}
    assert W.deferred_full_tier({"gate": DEFERRED}) is True
    assert W.gate_evidence(finish, None, None, stop_gate_record={"gate": DEFERRED}) is None


@pytest.mark.parametrize("record", [
    None,                                                                   # a reading recorded before SEL-072
    {},                                                                     # a project with no slices: no plan
    {"gate": {"tier": GP.TIER_SCOPED, "reason": "slices: core", "outcome": GP.OUTCOME_PASS, "gate_run": "g"}},
    {"gate": {"tier": GP.TIER_FULL, "reason": "x"}},                        # full, not deferred
])
def test_a_stop_gate_that_deferred_nothing_is_read_as_before(record):
    ev = W.gate_evidence({"stop_gate": _reading("sg-1")}, None, None, stop_gate_record=record)
    assert ev == {"source": "stop_gate", "checks_run": 1, "checks_evidential": 1, "event_id": "sg-1"}


def test_a_full_gate_run_still_stands_beside_a_deferred_stop_gate():
    run = {"event_id": "g-1", "payload": {"tier": GP.TIER_FULL, "reason": "no_slices", "outcome": GP.OUTCOME_PASS}}
    ev = W.gate_evidence({"stop_gate": _reading("sg-1")}, None, None, run, stop_gate_record={"gate": DEFERRED})
    assert ev["source"] == "gate_run" and GP.full_pass_evidence(ev)


@pytest.mark.parametrize("regate", [
    {"ok": True, "tier": GP.TIER_SCOPED, "gate_run": "g-2"},                # a scoped re-gate is not the full gate
])
def test_evidence_narrower_than_the_deferred_full_gate_is_not_evidence(regate):
    finish = {"stop_gate": _reading("sg-1")}
    assert W.gate_evidence(finish, regate, None, stop_gate_record={"gate": DEFERRED}) is None
    # Without the deferral the same re-gate is R26 evidence, as before.
    assert W.gate_evidence(finish, regate, None)["source"] == "regate"


def test_the_merge_round_reads_the_stop_gate_record_the_finish_names(tmp_path):
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    ev = make_event(Q.EVENT_STOP_GATE, "dispatcher", "accepted", {"task_id": "t", "verdict": "pass", "gate": DEFERRED})
    append_event(tmp_path, ev)
    events = read_events(tmp_path)
    assert W.stop_gate_record(events, {"stop_gate": _reading(ev["event_id"])})["gate"] == DEFERRED
    assert W.stop_gate_record(events, {"stop_gate": _reading("not-there")}) is None
    assert W.stop_gate_record(events, {"stop_gate": {"verdict": "pass"}}) is None


# ======================================================================== the merge round (a real pass, the stub)

def _finished(p) -> dict:
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED][-1]


def _on_main(p, rel) -> bool:
    return subprocess.run(["git", "-C", str(p), "cat-file", "-e", f"main:{rel}"], capture_output=True).returncode == 0


def _scenario(tmp_path, neo4j_driver, dc, monkeypatch, *, gate_command: str, gate: dict | None):
    """A task whose session's Stop gate passed with one evidential check and recorded `gate` as its plan."""
    p = make_project(tmp_path, dispatch_extra={"gate_command": gate_command})
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-04T00:00:01Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "worktree_name": "a"}})
    sg = make_event(Q.EVENT_STOP_GATE, "dispatcher", "accepted",
                    {"task_id": "a", "verdict": "pass", **({"gate": gate} if gate else {})})
    append_event(p, sg)
    subprocess.run(["git", "-C", str(p), "commit", "-q", "-am", "stop gate"], check=True, capture_output=True)
    monkeypatch.setattr(S, "_gate_reading", lambda *a, **k: _reading(sg["event_id"]))
    fulls = []
    real_plan = GP.plan

    def plan(*a, **k):
        fulls.append(k.get("full", False))
        return real_plan(*a, **k)

    monkeypatch.setattr(GP, "plan", plan)
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return p, _finished(p), fulls


@neo4j_tests
def test_the_merge_round_runs_the_deferred_full_gate_and_merges_on_its_gate_run(tmp_path, neo4j_driver, dc,
                                                                                monkeypatch):
    p, fin, fulls = _scenario(tmp_path, neo4j_driver, dc, monkeypatch, gate_command="true", gate=DEFERRED)
    assert fin["outcome"] == "merged", fin
    ev = fin["merge"]["gate_evidence"]
    assert ev["source"] == "merge_gate" and GP.full_pass_evidence(ev), ev
    runs = [e for e in read_events(p) if e["event_type"] == GP.EVENT_GATE_RUN]
    assert ev["gate"]["gate_run"] in {e["event_id"] for e in runs}
    assert fulls == [True]                                     # the round asked the planner for the full gate
    assert _on_main(p, "out/a.txt")


@neo4j_tests
def test_the_merge_round_blocks_when_the_deferred_full_gate_fails(tmp_path, neo4j_driver, dc, monkeypatch):
    p, fin, _ = _scenario(tmp_path, neo4j_driver, dc, monkeypatch, gate_command="false", gate=DEFERRED)
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    assert fin["merge"]["evidence_gate"] is True
    assert not _on_main(p, "out/a.txt")


@neo4j_tests
def test_a_stop_gate_that_deferred_nothing_still_merges_on_its_checks(tmp_path, neo4j_driver, dc, monkeypatch):
    """R26 unchanged: the round runs no gate of its own (a failing gate command proves it ran none)."""
    p, fin, fulls = _scenario(tmp_path, neo4j_driver, dc, monkeypatch, gate_command="false", gate=None)
    assert fin["outcome"] == "merged", fin
    assert fin["merge"]["gate_evidence"]["source"] == "stop_gate"
    assert fulls == []
    assert _on_main(p, "out/a.txt")


# ======================================================================== a superseded return is not a return

PRODUCER, TASK_ID = "seldon", "d0cedd1b-6c16-4f71-b7d1-7648644893f8"


def _consumer(tmp_path: Path) -> Path:
    import yaml
    p = tmp_path / "factory"
    (p / "cc_tasks").mkdir(parents=True)
    for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", *args], cwd=p, check=True, capture_output=True)
    (p / "seldon.yaml").write_text(yaml.safe_dump({
        "project": {"name": "factory", "domain": "research", "slug": "factory"},
        "neo4j": {"database": TEST_DATABASE, "uri": os.getenv("NEO4J_URI", "bolt://localhost:7687")},
        "event_store": {"path": "seldon_events.jsonl"}}), encoding="utf-8")
    return p


def _return_file(p: Path, name: str) -> str:
    rel = f"cc_tasks/{name}.md"
    (p / rel).write_text(f"# {name}\n\n**Status:** proposed\n**Returns:** {PRODUCER}:{TASK_ID} (SEL-112)\n",
                         encoding="utf-8")
    return rel


def _node(driver, aid: str, rel: str, state: str) -> None:
    with driver.session(database=TEST_DATABASE) as s:
        s.run("CREATE (t:Artifact:ResearchTask {artifact_id: $id, source_file: $f, state: $st})",
              id=aid, f=rel, st=state)


@neo4j_tests
def test_a_superseded_return_is_skipped_and_its_re_filing_is_the_return(tmp_path, neo4j_driver):
    p = _consumer(tmp_path)
    base = _return_file(p, "2026-12-04_FAC-241_read_sel_112_s_answer")
    refiled = _return_file(p, "2026-12-04_FAC-241R_read_sel_112_s_answer")
    subprocess.run(["git", "add", "-A"], cwd=p, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "returns"], cwd=p, check=True, capture_output=True)
    _node(neo4j_driver, "sel132-base", base, "superseded")
    _node(neo4j_driver, "sel132-refiled", refiled, "proposed")
    found = RT.find_return(p, PRODUCER, TASK_ID)
    assert found.rel_path == refiled and found.registered == "sel132-refiled", found
    assert found.problems == [] and found.committed


@neo4j_tests
def test_two_live_returns_are_still_refused(tmp_path, neo4j_driver):
    p = _consumer(tmp_path)
    a = _return_file(p, "2026-12-04_FAC-241_read_sel_112_s_answer")
    b = _return_file(p, "2026-12-04_FAC-241R_read_sel_112_s_answer")
    subprocess.run(["git", "add", "-A"], cwd=p, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "returns"], cwd=p, check=True, capture_output=True)
    _node(neo4j_driver, "sel132-a", a, "proposed")
    _node(neo4j_driver, "sel132-b", b, "proposed")
    found = RT.find_return(p, PRODUCER, TASK_ID)
    assert any("2 files return this task" in x for x in found.problems), found


@neo4j_tests
def test_a_return_whose_only_file_is_superseded_is_no_return(tmp_path, neo4j_driver):
    p = _consumer(tmp_path)
    base = _return_file(p, "2026-12-04_FAC-241_read_sel_112_s_answer")
    subprocess.run(["git", "add", "-A"], cwd=p, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "returns"], cwd=p, check=True, capture_output=True)
    _node(neo4j_driver, "sel132-only", base, "superseded")
    assert RT.find_return(p, PRODUCER, TASK_ID) is None
