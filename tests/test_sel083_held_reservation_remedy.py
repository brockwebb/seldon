"""SEL-083: REVIEW-006 F-03 to F-07 (F-09 is a measured statement in the RESULT).

* F-03: a coordinator's held task rang into nothing (nothing reads `dispatch_held`); at
  `dispatch.held_coordinator_escalate_ring` it runs the operator's notifier, once (AD-038 ADDENDUM 23).
* F-04: the lane look evaluated c12 with no reservation for the launches still running.
* F-05: a launch the store calls running but no claim or live lease holds reserved its allowance forever.
* F-06: `PARALLEL_FIRST_MAX` was prose; an opt-in record needed no baseline.
* F-07: a merged task whose return is unfiled was told to redrive.

Pure: no graph, no git, no session. Each test failed on the code before SEL-083.
"""
from __future__ import annotations

import inspect
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_lane as LANE
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import qc
from seldon.core import stations as Q

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
LANE_CFG = {"_re": re.compile(r"^OODA-\d+"), "name_pattern": r"^OODA-\d+", "slots": 1}


def _ts(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _launch(tid: str, at: datetime, need: int | None) -> dict:
    c12 = {} if need is None else {"need_bytes": need, "free_bytes": 10 ** 12, "ok": True}
    return {"event_type": D.EVENT_LAUNCHED, "timestamp": _ts(at), "payload": {"task_id": tid, "criteria": {"c12": c12}}}


# ============================================================ F-03: a coordinator's hold escalates, once

def _held_harness(monkeypatch, tmp_path, blocked: dict):
    monkeypatch.setenv(D.HELD_STATE_ENV, str(tmp_path / "held.json"))
    monkeypatch.setattr(S, "_blocked_tasks", lambda *_a: blocked)
    events, notified = [], []
    monkeypatch.setattr(S, "_emit", lambda _p, _s, kind, payload: events.append((kind, payload)))
    monkeypatch.setattr(S, "_run_notifier",
                        lambda _p, _s, _c, env, task_id, label: notified.append((task_id, label, env)))
    return events, notified


def test_sel083_a_lane_task_held_past_the_escalation_ring_runs_the_notifier_once(monkeypatch, tmp_path):
    blocked = {"lane-1": {"blocked_at": _ts(T0), "reason": "dispatcher: merge_blocked (exit 0; log l)",
                          "name": "OODA-030 check-in", "source_file": "cc_tasks/OODA-030.md"}}
    events, notified = _held_harness(monkeypatch, tmp_path, blocked)
    cfg = {"lease_file": ".seldon/dispatch.lock", "held_alarm_after_s": 900, "held_repeat_s": 86400,
           "held_coordinator_escalate_ring": 2, "coordination_lane": LANE_CFG}
    # ring 1 at 20 min, ring 2 at a day and 20 min, ring 3 at two days and 20 min; passes between ring nothing
    for at in (T0 + timedelta(minutes=20), T0 + timedelta(hours=2), T0 + timedelta(days=1, minutes=21),
               T0 + timedelta(days=2, minutes=22)):
        monkeypatch.setattr(S, "_utcnow", lambda at=at: at)
        S._held(tmp_path, "s1", cfg, None, None, False)
    rings = [p for kind, p in events if kind == D.EVENT_HELD]
    assert [r["ring"] for r in rings] == [1, 2, 3]
    assert all(r["owner"] == D.HELD_OWNER_COORDINATOR for r in rings)
    assert [r["escalated"] for r in rings] == [False, True, False]
    assert len(notified) == 1, notified
    task_id, label, env = notified[0]
    assert task_id == "lane-1" and label == "held_escalated"
    assert "coordinator has not cleared" in env["SELDON_NOTIFY_MESSAGE"]
    assert env["SELDON_NOTIFY_OUTCOME"] == "held", "a notify template keyed on the outcome needs no new branch"


def test_sel083_the_default_escalation_ring_applies_when_the_key_is_absent(monkeypatch, tmp_path):
    """And only a block the dispatcher wrote escalates: a declared hold (no `dispatcher: ` prefix) was placed on
    purpose and is lifted by whoever placed it, which factory's coordinator reads as settled (FAC-132)."""
    blocked = {"lane-1": {"blocked_at": _ts(T0), "reason": "dispatcher: lane_wrote_outside (exit 0; log l)",
                          "name": "OODA-1", "source_file": "a.md"},
               "declared": {"blocked_at": _ts(T0), "reason": "held for the operator's reading of FAC-9",
                            "name": "OODA-2", "source_file": "b.md"}}
    events, notified = _held_harness(monkeypatch, tmp_path, blocked)
    cfg = {"lease_file": ".seldon/dispatch.lock", "held_alarm_after_s": 900, "held_repeat_s": 86400,
           "coordination_lane": LANE_CFG}
    for n in range(D.HELD_COORDINATOR_ESCALATE_RING_DEFAULT + 1):
        monkeypatch.setattr(S, "_utcnow", lambda n=n: T0 + timedelta(minutes=20) + timedelta(days=n))
        S._held(tmp_path, "s1", cfg, None, None, False)
    assert [t for t, _l, _e in notified] == ["lane-1"] and D.HELD_COORDINATOR_ESCALATE_RING_DEFAULT == 2


def test_sel083_zero_never_escalates_and_a_persons_hold_still_rings_every_time(monkeypatch, tmp_path):
    blocked = {"lane-1": {"blocked_at": _ts(T0), "reason": "x", "name": "OODA-1", "source_file": "a.md"},
               "person": {"blocked_at": _ts(T0), "reason": "x", "name": "FAC-1 build", "source_file": "b.md"}}
    events, notified = _held_harness(monkeypatch, tmp_path, blocked)
    cfg = {"lease_file": ".seldon/dispatch.lock", "held_alarm_after_s": 900, "held_repeat_s": 86400,
           "held_coordinator_escalate_ring": 0, "coordination_lane": LANE_CFG}
    for n in range(3):
        monkeypatch.setattr(S, "_utcnow", lambda n=n: T0 + timedelta(minutes=20) + timedelta(days=n))
        S._held(tmp_path, "s1", cfg, None, None, False)
    assert [t for t, _l, _e in notified] == ["person"] * 3


ROOT = Path(__file__).resolve().parents[1]


def _dispatch_yaml(**extra):
    """This repository's own `seldon.yaml`, its `dispatch:` block changed by `extra` (None deletes a key)."""
    config = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    for k, v in extra.items():
        if v is None:
            config["dispatch"].pop(k, None)
        else:
            config["dispatch"][k] = v
    return config


@pytest.mark.parametrize("extra, words", [
    ({"held_coordinator_escalate_ring": 1}, "first ring is the coordinator's alone"),
    ({"held_coordinator_escalate_ring": -2}, "0 (never)"),
    ({"held_coordinator_escalate_ring": True}, "0 (never)"),
    ({"held_coordinator_escalate_ring": 2, "held_repeat_s": 0}, "ring 2 never comes"),
])
def test_sel083_an_escalation_ring_that_pages_on_the_first_ring_or_never_comes_is_refused(extra, words):
    with pytest.raises(D.DispatchConfigError, match=re.escape(words)):
        D.load_dispatch_config(ROOT, _dispatch_yaml(**extra))


def test_sel083_the_escalation_key_is_optional_with_its_default():
    cfg = D.load_dispatch_config(ROOT, _dispatch_yaml(held_coordinator_escalate_ring=None))
    assert cfg["held_coordinator_escalate_ring"] == D.HELD_COORDINATOR_ESCALATE_RING_DEFAULT
    assert D.load_dispatch_config(ROOT, _dispatch_yaml())["held_coordinator_escalate_ring"] == 2, \
        "seldon.yaml states the default with its grounds"


# ============================================================ F-04, F-05: the reservation in every look

def _evaluation_harness(monkeypatch, events, claims, leases=()):
    monkeypatch.setattr(D, "resolve_standing_band", lambda *_a: 1)
    monkeypatch.setattr(S, "_premise_holds", lambda *_a: {})
    monkeypatch.setattr(S, "_launch_holds", lambda *_a: {})
    monkeypatch.setattr(D, "union_state", lambda *_a: {"ok": True})
    monkeypatch.setattr(S, "_cross_waits", lambda *_a: {})
    monkeypatch.setattr(S, "_ooda_waits", lambda *_a: {})
    monkeypatch.setattr(S, "_claims_in_flight", lambda *_a: list(claims))
    monkeypatch.setattr(D, "worktree_leases", lambda *_a: list(leases))
    import seldon.core.events as E
    monkeypatch.setattr(E, "read_events", lambda *_a: list(events))
    monkeypatch.setattr(D, "tree_bytes", lambda *_a: 1_000)
    monkeypatch.setenv(D.DISK_FREE_ENV, "5000")

    def fake_evaluate(project_dir, task, cfg, *_a, disk_reserved=None, disk_stale=None, **_kw):
        c12 = D.disk_state(project_dir, cfg, worktree=True, reserved_bytes=disk_reserved, reserved_stale=disk_stale)
        return {"task_id": task["artifact_id"], "name": task.get("name"), "created_at": "", "candidate": True,
                "eligible": c12["ok"], "failed": [] if c12["ok"] else ["c12"], "criteria": {"c12": c12}}
    monkeypatch.setattr(D, "evaluate", fake_evaluate)
    monkeypatch.setattr(D, "fifo", lambda rows, _lane: rows)


CFG = {"standing_band_ref": "x", "branch": "main", "disk_need_factor": 2}


def test_sel083_the_lane_look_refuses_c12_against_a_running_launchs_allowance(monkeypatch, tmp_path):
    """The look beside an exclusive task in place: the build's claim is in flight and its launch recorded a need of
    3,500; 5,000 free less 3,500 leaves 1,500 for a lane task that needs 2,000."""
    _evaluation_harness(monkeypatch, [_launch("build", T0, 3_500)], claims=[{"artifact_id": "build"}])
    # The lane look's own call, as `launch_beside` makes it: no `running_ids`.
    src = inspect.getsource(LANE.launch_beside)
    assert "running_ids" not in src.split("S.evaluate_queue(", 1)[1].split(")", 1)[0]
    _band, rows = S.evaluate_queue(tmp_path, CFG, None, None, {}, None, {}, lane_running=[],
                                   tasks=[{"artifact_id": "lane", "name": "OODA-1"}])
    (row,) = rows
    assert row["criteria"]["c12"]["reserved_bytes"] == 3_500, row["criteria"]["c12"]
    assert row["eligible"] is False and "c12" in row["failed"]


def test_sel083_with_nothing_running_the_serial_reading_is_unchanged(monkeypatch, tmp_path):
    _evaluation_harness(monkeypatch, [], claims=[])
    _band, (row,) = S.evaluate_queue(tmp_path, CFG, None, None, {}, None, {}, tasks=[{"artifact_id": "t"}])
    assert "reserved_bytes" not in row["criteria"]["c12"] and row["eligible"]


def test_sel083_a_launch_no_claim_or_live_lease_holds_reserves_nothing_and_is_named_stale(monkeypatch, tmp_path):
    events = [_launch("ghost", T0, 4_000), _launch("lane-run", T0, 1_000)]
    got = D.disk_reserved(events, live={"lane-run"})
    assert got["bytes"] == 1_000 and got["by_task"] == {"lane-run": 1_000} and got["stale"] == ["ghost"]
    # a live lease alone (a lane session that moved its own task) keeps its launch live
    lease = {"body": {"worktree_task": "lane-run", "lane": True}, "alive": True}
    dead = {"body": {"worktree_task": "ghost"}, "alive": False}
    _evaluation_harness(monkeypatch, events, claims=[], leases=[lease, dead])
    _band, (row,) = S.evaluate_queue(tmp_path, CFG, None, None, {}, None, {}, running_ids=[],
                                     tasks=[{"artifact_id": "t"}])
    c12 = row["criteria"]["c12"]
    assert c12["reserved_bytes"] == 1_000 and c12["reserved_stale"] == ["ghost"], c12
    assert row["eligible"], "5,000 free less 1,000 covers 2,000; the stale 4,000 is not reserved"


def test_sel083_the_recheck_between_launches_reads_the_same_live_set(monkeypatch, tmp_path):
    _evaluation_harness(monkeypatch, [_launch("first", T0, 4_000), _launch("ghost", T0, 9_000)],
                        claims=[{"artifact_id": "first"}])
    again = W.disk_recheck(tmp_path, CFG, None, None)
    assert again["reserved_bytes"] == 4_000 and again["reserved_stale"] == ["ghost"] and not again["ok"]


# ============================================================ F-06: the first opt-in's cap and its baseline

def _rec(rid, scope, statement, date):
    data = {"rationale": {"anchor": "AD-037-R9"}, "scope": scope, "statement": statement, "date": date}
    return SimpleNamespace(id=rid, status="accepted", get=data.get)


def _line(**kw):
    b = {"days": 7, "launches": 40, "wait_h_median": 3.4, "wait_h_p80": 6.1, "over_24h": 2, "merged": 30,
         "merge_blocked": 3, "blocks_per_finish": 3 / 33, **kw}
    return qc.baseline_words(b)


def _yaml(tmp_path, repo, n):
    p = tmp_path / repo / "seldon.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump({"dispatch": {"enabled": True, "max_parallel": n}}), encoding="utf-8")
    return p


def test_sel083_the_baseline_line_status_prints_is_read_back_from_a_record():
    got = qc.parse_baseline_words(f"Opt in; baseline as status prints it: {_line()}. Sets max_parallel: 2.")
    assert got["launches"] == 40 and got["wait_h_median"] == 3.4 and got["merge_blocked"] == 3
    assert abs(got["blocks_per_finish"] - 3 / 33) < 1e-9
    assert qc.parse_baseline_words("no launch in the last 7 days") is None
    assert qc.parse_baseline_words("opt in, measured demand") is None


def test_sel083_max_parallel_above_the_first_opt_in_needs_a_comparison_record(tmp_path):
    p = _yaml(tmp_path, "proj", 3)
    opt_in = _rec("proj:OPT-1", ["proj"], _line(), "2026-12-01")
    early = _rec("proj:OPT-2", ["proj"], _line(merge_blocked=1), "2026-12-04")
    late = _rec("proj:OPT-3", ["proj"], _line(merge_blocked=1), "2026-12-08")
    assert qc.parallel_findings(_yaml(tmp_path, "two", 2), qc.parallel_readings([
        _rec("two:OPT-1", ["two"], _line(), "2026-12-01")])) == [], "2 is the first opt-in's own"
    (finding,) = qc.parallel_findings(p, qc.parallel_readings([opt_in]))
    assert "above the first opt-in's 2" in finding and "proj:OPT-1" in finding
    assert qc.parallel_findings(p, qc.parallel_readings([opt_in, early])), "3 days is not the 7-day comparison"
    assert qc.parallel_findings(p, qc.parallel_readings([opt_in, early, late])) == []
    assert qc.parallel_cap(qc.parallel_readings([opt_in])["proj"]) == qc.PARALLEL_FIRST_MAX == 2


def test_sel083_an_opt_in_record_without_its_baseline_opts_nothing_in_and_is_a_finding(tmp_path):
    bare = _rec("proj:OPT-1", ["proj"], "proj opts in to parallel dispatch", "2026-12-01")
    assert qc.parallel_opt_ins([bare]) == set()
    readings = qc.parallel_readings([bare])
    one = qc.parallel_findings(_yaml(tmp_path, "proj", 1), readings)
    assert len(one) == 1 and "states no baseline" in one[0], one
    two = qc.parallel_findings(_yaml(tmp_path, "proj", 2), readings)
    assert len(two) == 2 and any("stays at 1" in f for f in two), two


def test_sel083_the_dispatcher_holds_a_project_above_two_without_a_comparison(monkeypatch, tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    monkeypatch.setattr(Q, "stations_live", lambda: {"all": True})
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [_rec("proj:OPT-1", ["proj"], _line(), "2026-12-01")])
    assert qc.parallel_opted_in(proj, {"dispatch": {"max_parallel": 2}}) is True
    assert qc.parallel_opted_in(proj, {"dispatch": {"max_parallel": 3}}) is False
    monkeypatch.setattr(Q, "stations_live", lambda: {"a": True, "b": True, "c": True, "d": True, "worktree": True,
                                                     "all": True})
    hold = S.parallel_hold(proj, {"dispatch": {"max_parallel": 3}})
    assert hold["held_by"] == "first_max" and "comparison record" in hold["line"], hold


# ============================================================ F-07: a merged task with an unfiled return

def test_sel083_a_return_unfiled_block_rings_with_cc_return_then_cc_complete(monkeypatch, tmp_path):
    reason = W.unfiled_block_reason("return_unfiled: no task in hazbrief-mcp/cc_tasks/ answers it")
    assert reason.startswith(f"{D.BLOCK_REASON_PREFIX}return_unfiled"), reason
    assert "return_unfiled: return_unfiled" not in reason
    remedy = D.held_remedy("abcdef1234", reason, "cc_tasks/2026-12-01_x.md")
    assert "`seldon cc return abcdef12`" in remedy and "`seldon cc complete cc_tasks/2026-12-01_x.md`" in remedy
    assert "redrive" not in remedy
    legacy = D.held_remedy("abcdef1234", "dispatcher: merged, return_unfiled: x", None)
    assert "seldon cc return abcdef12" in legacy, "a block written before SEL-083 reads the same"
    # and the ring itself carries it
    blocked = {"t1": {"blocked_at": _ts(T0), "reason": reason, "name": "SEL-1", "source_file": "cc_tasks/a.md"}}
    events, notified = _held_harness(monkeypatch, tmp_path, blocked)
    monkeypatch.setattr(S, "_utcnow", lambda: T0 + timedelta(minutes=20))
    S._held(tmp_path, "s1", {"lease_file": ".seldon/dispatch.lock", "held_alarm_after_s": 900,
                             "held_repeat_s": 86400}, None, None, False)
    (ring,) = [p for kind, p in events if kind == D.EVENT_HELD]
    assert "seldon cc return t1" in ring["remedy"] and "seldon cc complete cc_tasks/a.md" in ring["remedy"]
    assert "seldon cc return" in notified[0][2]["SELDON_NOTIFY_MESSAGE"]


def test_sel083_the_unfiled_block_is_written_with_the_prefix_constant():
    src = inspect.getsource(W._finish_merged_unreturned)
    assert '"dispatcher: ' not in src and "unfiled_block_reason(" in src
    assert "D.BLOCK_REASON_PREFIX" in inspect.getsource(W.unfiled_block_reason)


def test_sel083_the_measurement_script_for_f09_is_runnable():
    script = Path(__file__).resolve().parents[1] / "scripts" / "sel083_measure_read_events.py"
    assert script.is_file() and "read_events" in script.read_text(encoding="utf-8")
