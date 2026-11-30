"""SEL-072 Part B: the stations and the completion record (REVIEW-003 F-09, F-11, F-12, F-14, F-15, F-20, F-21).

`cc_tasks/2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings.md`;
rulings AD-034 ADDENDUM 18 (R26, R41 amended), AD-037 ADDENDUM 09 (R25, R9 read in status) and AD-038 ADDENDUM 21
(R27 amended).

* F-09: the merge round asserts its R26 evidence (`completion_gate.evidence_refusal`) before the fast-forward, so the
  completion's refusal can never fire with the code already on main.
* F-11: the branch-store andon read (a KLUDGE whose teardown date, 2026-11-29, passed with no launch on record before
  SEL-065's merge in seldon or any consumer) is removed.
* F-12, F-15: `merge_completion` takes a source only from `gate_evidence`'s vocabulary, requires the id that source
  names, records the id's kind (`completion_gate_kind`), and a Stop gate's evidence names its `stop_gate` event.
* F-14: the parallel supervisor's inspector records its first inspection of each launch (`supervisor_inspected`), and
  `seldon dispatch status` says when the newest was, or that none is on record.
* F-20: a premise check that timed out is a wait until `dispatch.stations.premise_timeouts_before_unrunnable`
  consecutive timeouts in one episode (Kubernetes' probe `failureThreshold`, default 3); then it is unrunnable.
* F-21: `stations._parse_ts` is defined once (None on an empty or malformed value), and every caller that subtracts
  its result handles None.
"""
from __future__ import annotations

import ast
import inspect
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import completion_gate as CG
from seldon.core import dispatch as D
from seldon.core import stations as Q
from seldon.core.artifacts import R41Refused
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")
CHILD = "11111111-2222-3333-4444-555555555555"


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


def _gitp(p: Path, *a):
    return subprocess.run(["git", *a], cwd=p, check=True, capture_output=True, text=True)


def _on_main(p, rel) -> bool:
    return subprocess.run(["git", "-C", str(p), "cat-file", "-e", f"main:{rel}"], capture_output=True).returncode == 0


# ================================================================== F-12, F-15: the merge's completion record

@pytest.mark.parametrize("evidence,ref,kind", [
    ({"source": "gate_run", "event_id": "e-1"}, "e-1", "gate_run"),
    ({"source": "merge_gate", "gate": {"ok": True, "gate_run": "e-2"}}, "e-2", "gate_run"),
    ({"source": "regate", "gate": {"ok": True, "gate_run": "e-3"}}, "e-3", "gate_run"),
    ({"source": "kept_regate", "regate_id": "r-9", "checks": 2}, "r-9", "regate"),
    ({"source": "gate_record", "record": {"coverage": {"covered": True, "recorded": "abc123"}, "ran": False}},
     "abc123", "ledger_commit"),
    ({"source": "stop_gate", "checks_run": 2, "checks_evidential": 1, "event_id": "sg-1"}, "sg-1", "stop_gate"),
])
def test_part_b_a_merge_completion_records_its_evidence_id_and_kind(tmp_path, evidence, ref, kind):
    props = CG.guard(tmp_path, "t", "in_progress", {"by": "merge", "evidence": evidence})
    assert props == {"completion_evidence": evidence["source"], "completion_gate": ref, "completion_gate_kind": kind}


@pytest.mark.parametrize("evidence", [
    {"source": "x"},                                                     # F-12: any truthy source passed
    {"source": "made_up", "event_id": "e-1"},
    {"source": "gate_run"},                                              # names no record
    {"source": "stop_gate", "checks_run": 1, "checks_evidential": 1},    # F-15: no stop_gate event named
    {"source": "kept_regate", "regate_id": None, "checks": 1},
])
def test_part_b_a_merge_completion_outside_the_vocabulary_or_naming_nothing_is_refused(tmp_path, evidence):
    assert CG.evidence_refusal(evidence)
    with pytest.raises(R41Refused, match="blocked_ungated"):
        CG.guard(tmp_path, "t", "in_progress", {"by": "merge", "evidence": evidence})


def test_part_b_the_research_domain_declares_the_kind_property():
    import yaml
    doc = yaml.safe_load(RESEARCH_YAML.read_text())
    props = doc["artifact_types"]["ResearchTask"]["properties"]
    assert "completion_gate_kind" in props


def test_part_b_the_stop_gate_reading_and_its_evidence_name_the_stop_gate_event(tmp_path):
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    append_event(tmp_path, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                                      {"task_id": "t", "child_session_id": "c", "source_file": "cc_tasks/x.md"}))
    gate = make_event(Q.EVENT_STOP_GATE, "dispatcher", "accepted",
                      {"task_id": "t", "child_session_id": "c", "verdict": "pass", "failed": [],
                       "parts": [{"part": "A", "checks": [{"command": "python -m pytest tests/", "outcome": "pass"}]}]})
    append_event(tmp_path, gate)
    reading = S._gate_reading(tmp_path, "t", "c")
    assert reading["event_id"] == gate["event_id"]
    ev = W.gate_evidence({"stop_gate": reading}, None, None)
    assert ev["source"] == "stop_gate" and ev["event_id"] == gate["event_id"]
    assert CG.merge_completion(ev)["completion_gate"] == gate["event_id"]


# ================================================================== F-09: evidence asserted before the fast-forward

@neo4j_tests
def test_part_b_evidence_the_completion_would_refuse_never_reaches_main(tmp_path, neo4j_driver, dc, monkeypatch):
    """REVIEW-003 F-09: before, `merge_completion` raised after the fast-forward (code on main, task in_progress).
    Now the round asserts the evidence first; evidence it cannot record is no evidence, so with no gate command the
    task is blocked `ungated` and nothing reaches main."""
    p = make_project(tmp_path, dispatch_extra={"gate_command": None})
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-11-29T00:00:01Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "worktree_name": "a"}})
    monkeypatch.setattr(W, "gate_evidence", lambda *a, **k: {"source": "stop_gate", "checks_run": 1,
                                                              "checks_evidential": 1})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    fin = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED][-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == W.UNGATED, fin
    assert not _on_main(p, "out/a.txt")


# ================================================================== F-11: the branch-store andon read is gone

def _andon(task_id: str, ts: str) -> str:
    ev = make_event(Q.EVENT_SESSION_STOP, "cc", "accepted",
                    {"task_id": task_id, "station": "operator", "kind": "andon", "reason": "stop", "by": "cc"})
    ev["timestamp"] = ts
    return json.dumps(ev) + "\n"


def _now(delta_s: int = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_s)).isoformat().replace("+00:00", "Z")


def _repo(tmp_path: Path) -> Path:
    p = tmp_path / "primary"
    p.mkdir()
    _gitp(p, "init", "-q", "-b", "main")
    _gitp(p, "config", "user.email", "t@t")
    _gitp(p, "config", "user.name", "t")
    launch = make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                        {"task_id": "task-0001-t", "source_file": "cc_tasks/t.md", "child_session_id": CHILD})
    launch["timestamp"] = "2026-11-29T00:00:00Z"
    append_event(p, launch)
    _gitp(p, "add", "-A")
    _gitp(p, "commit", "-q", "-m", "init")
    return p


def test_part_b_an_andon_only_on_the_branch_is_not_read(tmp_path):
    """The session writes its own branch's store; since SEL-065 `seldon dispatch stop` writes the primary's."""
    p = _repo(tmp_path)
    _gitp(p, "checkout", "-q", "-b", "wt")
    with (p / "seldon_events.jsonl").open("a") as fh:
        fh.write(_andon("task-0001-t", _now(-5)))
    _gitp(p, "commit", "-q", "-am", "session")
    _gitp(p, "checkout", "-q", "main")
    assert W.launch_andon_stops(p, "task-0001-t", CHILD) == []


def test_part_b_an_andon_in_the_primarys_store_is_still_read(tmp_path):
    p = _repo(tmp_path)
    with (p / "seldon_events.jsonl").open("a") as fh:
        fh.write(_andon("task-0001-t", _now(-5)))
    (stop,) = W.launch_andon_stops(p, "task-0001-t", CHILD)
    assert stop["kind"] == "andon"


def test_part_b_the_kludge_is_gone():
    src = inspect.getsource(W.launch_andon_stops)
    assert "# KLUDGE:" not in src and "WT.show" not in src


# ================================================================== F-14: the supervisor's inspection on record

def test_part_b_the_supervisors_inspector_records_its_first_inspection_once(tmp_path):
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    calls = []
    inspector = W.recorded_inspector(lambda: calls.append(1) or {"reap": None}, tmp_path, "t", "c")
    for _ in range(3):
        assert inspector() == {"reap": None}
    rows = [e for e in read_events(tmp_path) if e["event_type"] == Q.EVENT_SUPERVISOR_INSPECTED]
    assert len(calls) == 3 and len(rows) == 1
    assert rows[0]["payload"] == {"task_id": "t", "child_session_id": "c", "error": None}
    assert W.recorded_inspector(None, tmp_path, "t", "c") is None


def test_part_b_dispatch_status_says_whether_a_supervisor_inspection_is_on_record(tmp_path, monkeypatch):
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    monkeypatch.setattr("seldon.core.qc.parallel_opted_in", lambda *_a: True)
    none = S.parallel_hold(tmp_path, {})
    assert none["supervisor_inspection"] is None and "no supervisor inspection on record" in none["line"]
    ev = make_event(Q.EVENT_SUPERVISOR_INSPECTED, "dispatcher", "accepted",
                    {"task_id": "abcdef0123", "child_session_id": "c", "error": None})
    append_event(tmp_path, ev)
    got = S.parallel_hold(tmp_path, {})
    assert got["supervisor_inspection"]["event_id"] == ev["event_id"]
    assert ev["timestamp"] in got["line"] and "abcdef01" in got["line"]


# ================================================================== F-20: a timeout waits before it is unrunnable

def test_part_b_the_timeout_threshold_is_a_station_key_with_kubernetes_default():
    assert Q.STATIONS_DEFAULTS["premise_timeouts_before_unrunnable"] == 3
    with pytest.raises(Q.StationsConfigError, match="premise_timeouts_before_unrunnable"):
        Q.load_stations_config({"stations": {"premise_timeouts_before_unrunnable": 0}})


def _timeout_ev(task_id: str, counts: dict) -> dict:
    return make_event(Q.EVENT_PREMISE_TIMED_OUT, "dispatcher", "accepted", {"task_id": task_id, "counts": counts})


def test_part_b_a_timeout_streak_is_consecutive_and_ends_at_a_launch():
    key = "3|the tool answers"
    evs = [_timeout_ev("t", {key: 1}), _timeout_ev("t", {key: 2})]
    assert Q.premise_timeout_streaks(evs, "t") == {key: 2}
    assert Q.premise_timeout_streaks([*evs, _timeout_ev("t", {})], "t") == {}       # a pass where it ran
    launch = make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted", {"task_id": "t"})
    assert Q.premise_timeout_streaks([*evs, launch], "t") == {}
    assert Q.premise_timeout_streaks(evs, "other") == {}


@neo4j_tests
def test_part_b_a_premise_that_times_out_waits_twice_and_is_unrunnable_on_the_third(tmp_path, neo4j_driver, dc):
    """REVIEW-003 F-20 as reported: one slow pass filed an Issue. Now the first two timeouts are a wait (no Issue);
    the third consecutive one is unrunnable with its Issue."""
    p = make_project(tmp_path, dispatch_extra={"stations": {"check_timeout_s": 0.3}})
    add_task(p, "s", "**Parts:** A 1.0.\n**Premises:**\n- premise: the slow tool answers | check: sleep 5\n")
    register(p, neo4j_driver, dc, "s", "2026-11-29T00:00:00Z")
    write_stub(p, {"s": {"write": {"out/s.txt": "s\n"}}})

    def refusals(reason):
        return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_REFUSED
                and (e.get("payload") or {}).get("reason") == reason]
    for n in (1, 2):
        res = run_cli(p, S.dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
        assert not refusals(Q.REFUSED_PREMISE_FALSE), n
        assert len(refusals(Q.REFUSED_PREMISE_WAITING)) == 1
    res = run_cli(p, S.dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    (false,) = refusals(Q.REFUSED_PREMISE_FALSE)
    assert false["false"][0]["outcome"] == "unrunnable" and false["issue_id"]
    assert not [e for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]


# ================================================================== F-21: one _parse_ts

def test_part_b_parse_ts_is_defined_once_with_one_contract():
    # SEL-077 (REVIEW-004 F-07): the one definition is now `seldon.core.timestamps.parse_ts`, which stations binds as
    # `_parse_ts`; stations defines none of its own.
    from seldon.core.timestamps import parse_ts
    tree = ast.parse(Path(Q.__file__).read_text(encoding="utf-8"))
    defs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_parse_ts"]
    assert defs == [] and Q._parse_ts is parse_ts
    assert Q._parse_ts("2026-11-29T00:00:00Z") == datetime(2026, 11, 29, tzinfo=timezone.utc)
    assert Q._parse_ts("not a time") is None and Q._parse_ts(None) is None and Q._parse_ts("") is None


def test_part_b_callers_that_subtract_a_timestamp_handle_a_bad_one(tmp_path):
    log = tmp_path / "x.log"
    log.write_text("=== 2026-11-29T00:00:05Z | dispatch | x\n"
                   + json.dumps({"type": "assistant", "timestamp": "garbage",
                                 "message": {"id": "m", "usage": {"input_tokens": 5}}}) + "\n", encoding="utf-8")
    assert Q.tokens_at(log, "2026-11-29T00:00:00Z", 60) == 0
    assert Q.tokens_at(log, "garbage", 60) is None
    assert Q.asleep_seconds("garbage", "2026-11-29T00:00:00Z", "") is None
    w = Q.wall_fields("garbage", "2026-11-29T00:00:00Z", 1.0)
    assert w["wall_seconds"] is None and w["asleep_s"] is None
    ok = make_event("dispatch_finished", "dispatcher", "accepted", {"task_id": "t"})
    bad = {**make_event("dispatch_finished", "dispatcher", "accepted", {"task_id": "t"}), "timestamp": "garbage"}
    assert isinstance(Q.floor_by_week(tmp_path, [ok, bad], 60, 3), list)
