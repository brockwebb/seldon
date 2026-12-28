"""SEL-345 Part A (AD-034-R39 as amended by ADDENDUM 65): a `main_red` Issue is resolved when its red ends.

`cc_tasks/2026-12-27_SEL-345_filings_315b0420_and_b25650cd_are_answered_a_main_red_issue_closes_whe.md`, from factory's
filing `315b0420`. A closure ends in two ways, a later scheduled run that passes and a branch that lands on a passing
full gate, and half of the closures on record ended the second way. The first half of this file reads the pairing of a
red with what ended it from planted events. The second half runs the scheduled gate, and one landing through the
dispatcher, against the test graph.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.core import gate_plan as GP
from seldon.core.artifacts import create_artifact
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, register, write_stub
from tests.test_sel055_scheduled_gate import _cfg, _finished, _once, _scheduled_repo, _seed_red, _sliced

T0 = datetime(2026, 12, 14, 2, 0, tzinfo=timezone.utc)
FULL = {"source": "merge_gate", "gate": {"tier": "full", "ok": True, "gate_run": "g1"}}
SCOPED = {"source": "merge_gate", "gate": {"tier": "scoped", "ok": True}}
RED_CMD = "echo 'FAILED tests/test_a.py::test_a - boom'; exit 1"


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


# ================================================================================ which red ended, and on what

def _ev(n: int, kind: str, payload: dict, eid: str) -> dict:
    return {"event_type": kind, "timestamp": (T0 + timedelta(minutes=n)).isoformat(), "event_id": eid,
            "payload": payload}


def _sched(n, outcome, eid):
    return _ev(n, GP.EVENT_GATE_RUN, {"call_site": "scheduled", "tier": "full", "outcome": outcome}, eid)


def _landed(n, eid, evidence, outcome="merged"):
    return _ev(n, "dispatch_finished", {"task_id": "t" * 36, "outcome": outcome,
                                        "merge": {"commit": "c" * 40, "gate_evidence": evidence}}, eid)


def _ended(events):
    return {red: e["event_id"] for red, e in GP.ended_reds(events).items()}


def test_every_red_of_a_closure_is_ended_by_the_scheduled_run_that_passed():
    # The Issue names the first red run; `main_red` returns the newest.
    events = [_sched(0, "fail", "r1"), _sched(1, "timeout", "r2")]
    assert _ended(events) == {} and GP.main_red(events)["event_id"] == "r2"
    events.append(_sched(2, "pass", "s1"))
    assert _ended(events) == {"r1": "s1", "r2": "s1"} and GP.main_red(events) is None


@pytest.mark.parametrize("outcome", ["merged", "return_unfiled", "parts_not_in_merge"])
def test_a_landing_on_a_passing_full_gate_ends_a_red_and_keeps_the_credit_for_it(outcome):
    events = [_sched(0, "fail", "r1"), _landed(1, "m0", SCOPED, outcome)]
    assert _ended(events) == {}, "a scoped gate does not end the closure"
    events += [_landed(2, "m1", FULL, outcome), _sched(3, "pass", "s1")]
    assert _ended(events) == {"r1": "m1"}


def test_an_earlier_closure_has_ended_while_a_later_one_is_live():
    events = [_sched(0, "fail", "r1"), _sched(1, "pass", "s1"), _sched(2, "fail", "r2")]
    assert _ended(events) == {"r1": "s1"} and GP.main_red(events)["event_id"] == "r2"


# ===================================================================================== the scheduled run and the Issue

def _issue(p, driver, dc, gate_run, *, issue_type="main_red", state="open"):
    from seldon.core.artifacts import transition_state
    aid = create_artifact(project_dir=p, driver=driver, database=NEO4J_DB, domain_config=dc, artifact_type="Issue",
                          properties={"name": f"{issue_type} {gate_run}", "description": "d", "issue_type": issue_type,
                                      "importance": "high", "urgency": "high", "detection_method": "build_failure",
                                      "target": "content", "gate_run": gate_run},
                          actor="dispatcher", authority="accepted")
    at = "open"
    for to in {"open": [], "blocked": ["in_progress", "blocked"], "wont_fix": ["wont_fix"]}[state]:
        transition_state(project_dir=p, driver=driver, database=NEO4J_DB, domain_config=dc, artifact_id=aid,
                         artifact_type="Issue", current_state=at, new_state=to, actor="cc", authority="accepted")
        at = to
    return aid


def _read(driver, aid):
    with driver.session(database=NEO4J_DB) as s:
        return dict(s.run("MATCH (i:Issue {artifact_id: $a}) RETURN i", a=aid).single()["i"])


def _run(p, tmp_path, cmd, driver, dc):
    return GATE.run_scheduled(p, _cfg(p, cmd, tmp_path / "notes.txt"), "due: test", driver=driver, database=NEO4J_DB,
                              domain_config=dc)


@pytest.fixture
def proj(tmp_path, neo4j_driver):
    p = _scheduled_repo(tmp_path)
    (p / "seldon.yaml").write_text("project: {name: t, domain: research}\n", encoding="utf-8")
    return p


def test_the_pass_that_ends_a_closure_resolves_the_issue_it_opened(proj, tmp_path, neo4j_driver, dc):
    first = _run(proj, tmp_path, RED_CMD, neo4j_driver, dc)
    aid = first["issue"]
    assert _read(neo4j_driver, aid)["state"] == "open"
    second = _run(proj, tmp_path, RED_CMD, neo4j_driver, dc)
    assert second["issues_resolved"] == [] and _read(neo4j_driver, aid)["state"] == "open", "still red"
    green = _run(proj, tmp_path, "true", neo4j_driver, dc)
    assert green["closed"] and green["issues_resolved"] == [aid]
    node = _read(neo4j_driver, aid)
    assert node["state"] == "resolved" and green["gate_run"] in node["resolution_notes"], node
    # The store holds it too: the graph is only its projection.
    moves = [e["payload"] for e in read_events(proj) if e["event_type"] == "artifact_state_changed"]
    assert [(m["artifact_id"], m["from_state"], m["to_state"]) for m in moves] == [(aid, "open", "resolved")]
    assert _run(proj, tmp_path, "true", neo4j_driver, dc)["issues_resolved"] == [], "a second green writes nothing"


def test_an_older_issue_is_resolved_by_the_next_green_and_others_are_left_alone(proj, tmp_path, neo4j_driver, dc):
    # Before this change: a red, its pass, and an Issue nothing closed.
    old_red = _run(proj, tmp_path, RED_CMD, None, None)
    old_green = _run(proj, tmp_path, "true", None, None)
    missed = _issue(proj, neo4j_driver, dc, old_red["gate_run"])
    stuck = _issue(proj, neo4j_driver, dc, old_red["gate_run"], state="blocked")
    refused = _issue(proj, neo4j_driver, dc, old_red["gate_run"], state="wont_fix")
    unknown = _issue(proj, neo4j_driver, dc, "a-run-this-store-does-not-hold")
    no_run = _issue(proj, neo4j_driver, dc, None)
    other = _issue(proj, neo4j_driver, dc, old_red["gate_run"], issue_type="merge_blocked")
    out = _run(proj, tmp_path, "true", neo4j_driver, dc)
    assert not out["closed"] and sorted(out["issues_resolved"]) == sorted([missed, stuck])
    for aid in (missed, stuck):
        node = _read(neo4j_driver, aid)
        assert node["state"] == "resolved" and old_green["gate_run"] in node["resolution_notes"], \
            "it names the pass that ended it, not the one that noticed"
    assert _read(neo4j_driver, refused)["state"] == "wont_fix"
    assert {_read(neo4j_driver, a)["state"] for a in (unknown, no_run, other)} == {"open"}


def test_a_graph_that_cannot_be_written_is_said_and_does_not_undo_the_pass(proj, tmp_path, neo4j_driver, dc,
                                                                           monkeypatch, capsys):
    aid = _run(proj, tmp_path, RED_CMD, neo4j_driver, dc)["issue"]
    from seldon.core import artifacts

    def down(*_a, **_k):
        raise OSError("the graph is down")
    with monkeypatch.context() as m:
        m.setattr(artifacts, "commit_writes", down)
        out = _run(proj, tmp_path, "true", neo4j_driver, dc)
    err = capsys.readouterr().err
    assert out["ok"] and out["closed"] and out["issues_resolved"] == []
    assert aid[:8] in err and "the graph is down" in err, err
    assert GP.main_red(read_events(proj)) is None and _read(neo4j_driver, aid)["state"] == "open"
    assert _run(proj, tmp_path, "true", neo4j_driver, dc)["issues_resolved"] == [aid], "the next green makes it good"


# ============================================================================================== the landing

def test_a_branch_that_lands_on_a_passing_full_gate_resolves_the_issue_of_the_red_it_ended(tmp_path, neo4j_driver, dc):
    p = _sliced(tmp_path, gate_command="! grep -l RED tests/*.py")
    red = _seed_red(p)
    aid = _issue(p, neo4j_driver, dc, red["event_id"])
    from tests.dispatch_scaffold import git
    git(p, "commit", "-q", "-am", "the Issue's own line")
    add_task(p, "a", "**Gate:** full")
    register(p, neo4j_driver, dc, "a", "2026-12-14T00:00:01Z")
    write_stub(p, {"a": {"write": {"docs/a.md": "a\n"}, "replace": {"tests/test_broken.py": ["RED", "fixed"]},
                         "worktree_name": "a"}})
    _once(p)
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "merged" and GP.full_pass_evidence(fin["merge"]["gate_evidence"]), json.dumps(fin)[:3000]
    assert GP.main_red(read_events(p)) is None, "the landing ended the closure"
    node = _read(neo4j_driver, aid)
    assert node["state"] == "resolved", node
    assert fin["task_id"] in node["resolution_notes"], node
    ev = fin["merge"]["gate_evidence"]
    assert (ev.get("event_id") or ev["gate"]["gate_run"]) in node["resolution_notes"], node
