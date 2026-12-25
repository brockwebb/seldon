"""SEL-075: AD-037-R9 as amended (AD-037 ADDENDUM 10).

Two things the ruling needs and nothing else:

* **The disk preflight reserves what running sessions may still write** (R9's second reason, held in part). c12 compares
  the volume's free space with the launch's own need. Under `max_parallel` above 1 a session admitted earlier may still
  write up to its own allowance, so the new launch's need is compared with free space less the allowances of every
  launch still running (the Kubernetes scheduler's rule: a pod is placed against allocatable less the requests of the
  pods already bound, not against what they happen to use now). The serial pass is unchanged.
* **`seldon dispatch status` shows the measured baseline a project's opt-in record states** (the demand condition is
  withdrawn; the record carries the project's own wait and merge-block figures instead).
"""
from __future__ import annotations

import inspect
from datetime import datetime, timedelta, timezone

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import qc
from seldon.core import stations as Q

T0 = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _ts(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _ev(kind: str, at: datetime, **payload) -> dict:
    return {"event_type": kind, "timestamp": _ts(at), "payload": payload}


def _launch(tid: str, at: datetime, need: int | None) -> dict:
    c12 = {} if need is None else {"need_bytes": need, "free_bytes": 10 ** 12, "ok": True}
    return _ev(D.EVENT_LAUNCHED, at, task_id=tid, criteria={"c12": c12})


# ============================================================ reason 2: the disk preflight under parallel dispatch

def test_reserved_counts_the_allowance_of_every_launch_still_running():
    events = [
        _launch("a", T0, 300),
        _launch("b", T0 + timedelta(minutes=1), 500),
        _ev("dispatch_finished", T0 + timedelta(minutes=2), task_id="b", outcome="merged"),
        _launch("c", T0 + timedelta(minutes=3), 700),
        # a relaunch of `a`: its newest launch is the one that runs
        _launch("a", T0 + timedelta(minutes=4), 400),
        # a launch recorded before c12 existed carries no need: it reserves nothing and is named
        _launch("old", T0 - timedelta(days=40), None),
    ]
    got = D.disk_reserved(events)
    assert got["bytes"] == 400 + 700, got
    assert got["by_task"] == {"a": 400, "c": 700}
    assert got["unmeasured"] == ["old"]


def test_disk_state_refuses_a_launch_the_running_allowances_leave_no_room_for(monkeypatch):
    monkeypatch.setattr(D, "tree_bytes", lambda *_a: 1_000)
    monkeypatch.setenv(D.DISK_FREE_ENV, "5000")
    cfg = {"branch": "main", "disk_need_factor": 2}
    alone = D.disk_state(D.Path("/tmp"), cfg, worktree=True)
    assert alone["ok"] and "reserved_bytes" not in alone, alone  # the serial reading is unchanged
    beside = D.disk_state(D.Path("/tmp"), cfg, worktree=True, reserved_bytes=3_500)
    assert beside["reserved_bytes"] == 3_500 and beside["need_bytes"] == 2_000
    assert beside["ok"] is False, beside  # 5000 free, 3500 reserved: 1500 < 2000
    room = D.disk_state(D.Path("/tmp"), cfg, worktree=True, reserved_bytes=3_000)
    assert room["ok"] is True, room


def test_the_parallel_evaluation_passes_the_reservation_and_the_serial_one_does_not(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(D, "resolve_standing_band", lambda *_a: 1)
    monkeypatch.setattr(S, "_premise_holds", lambda *_a: {})
    monkeypatch.setattr(S, "_launch_holds", lambda *_a: {})
    monkeypatch.setattr(D, "union_state", lambda *_a: {"ok": True})
    monkeypatch.setattr(S, "_cross_waits", lambda *_a: {})
    monkeypatch.setattr(S, "_ooda_waits", lambda *_a: {})
    monkeypatch.setattr(S, "read_events", lambda *_a: [_launch("r", T0, 900)], raising=False)
    import seldon.core.events as E
    monkeypatch.setattr(E, "read_events", lambda *_a: [_launch("r", T0, 900)])

    def fake_evaluate(*_a, **kw):
        seen.append(kw.get("disk_reserved"))
        return {"task_id": "t", "created_at": "", "candidate": False, "eligible": False, "failed": [],
                "criteria": {}, "name": "t"}
    monkeypatch.setattr(D, "evaluate", fake_evaluate)
    monkeypatch.setattr(D, "fifo", lambda rows, _lane, first=(), fixes=(): rows)
    # SEL-083 (REVIEW-006 F-05): the reservation reads the store against the launches the pass sees live; here none
    # but the parallel pass's own `running_ids`, so the serial call sees "r" as stale and reserves 0 for it.
    monkeypatch.setattr(S, "_claims_in_flight", lambda *_a: [])
    monkeypatch.setattr(D, "worktree_leases", lambda *_a: [])
    cfg = {"standing_band_ref": "x", "lease_file": ".seldon/dispatch.lock"}
    S.evaluate_queue(tmp_path, cfg, None, None, {}, None, {}, running_ids=["r"], tasks=[{"artifact_id": "t"}])
    S.evaluate_queue(tmp_path, cfg, None, None, {}, None, {}, tasks=[{"artifact_id": "t"}])
    assert seen == [900, 0], seen  # SEL-083: the serial call names "r" stale; no claim or lease holds it


def test_a_launch_later_in_the_same_parallel_pass_reserves_the_ones_before_it(monkeypatch, tmp_path):
    import seldon.core.events as E
    monkeypatch.setattr(E, "read_events", lambda *_a: [_launch("first", T0, 4_000)])
    monkeypatch.setattr(D, "tree_bytes", lambda *_a: 1_000)
    monkeypatch.setenv(D.DISK_FREE_ENV, "5000")
    monkeypatch.setattr(S, "_claims_in_flight", lambda *_a: [{"artifact_id": "first"}])
    monkeypatch.setattr(D, "worktree_leases", lambda *_a: [])
    again = W.disk_recheck(tmp_path, {"branch": "main", "disk_need_factor": 2, "lease_file": ".seldon/dispatch.lock"},
                           None, None)
    assert again["reserved_bytes"] == 4_000 and again["ok"] is False, again
    assert "disk_recheck(" in inspect.getsource(W._launch_planned)


# ============================================================ the opt-in record's baseline, shown by status

def test_baseline_is_the_projects_own_wait_and_merge_blocks_over_the_window():
    created = lambda tid, at: _ev("artifact_created", at, artifact_id=tid, artifact_type="ResearchTask")
    events = [
        created("a", T0 - timedelta(days=3, hours=2)),
        _launch("a", T0 - timedelta(days=3), 1),          # waited 2 h
        _ev("dispatch_finished", T0 - timedelta(days=3) + timedelta(hours=1), task_id="a", outcome="merged"),
        created("b", T0 - timedelta(days=2, hours=10)),
        _launch("b", T0 - timedelta(days=2), 1),          # waited 10 h
        _ev("dispatch_finished", T0 - timedelta(days=2) + timedelta(hours=1), task_id="b",
            outcome="merge_blocked"),
        created("c", T0 - timedelta(days=1, hours=30)),
        _launch("c", T0 - timedelta(days=1), 1),          # waited 30 h
        _launch("c", T0 - timedelta(hours=5), 1),         # a relaunch is not a second wait
        _ev("dispatch_finished", T0 - timedelta(hours=4), task_id="c", outcome="merged"),
        created("old", T0 - timedelta(days=20)),
        _launch("old", T0 - timedelta(days=9), 1),        # outside the window
    ]
    b = qc.parallel_baseline(events, now=T0)
    assert b["days"] == qc.PARALLEL_BASELINE_DAYS == 7
    assert b["launches"] == 3 and b["wait_h_median"] == 10.0 and b["wait_h_p80"] == 30.0, b
    assert b["over_24h"] == 1
    assert b["merged"] == 2 and b["merge_blocked"] == 1
    assert abs(b["blocks_per_finish"] - 1 / 3) < 1e-9


def test_an_empty_window_says_so_rather_than_printing_zeros():
    b = qc.parallel_baseline([], now=T0)
    assert b["launches"] == 0 and b["wait_h_median"] is None and b["blocks_per_finish"] is None


def test_status_names_the_amended_ruling_and_the_baseline_the_record_states(tmp_path, monkeypatch):
    live = {"a": True, "b": True, "c": True, "d": True, "worktree": True, "all": True}
    monkeypatch.setattr(Q, "stations_live", lambda: live)
    monkeypatch.setattr(qc, "parallel_opted_in", lambda *_a: False)
    hold = S.parallel_hold(tmp_path, {})
    assert hold["held_by"] == "opt_in"
    assert hold["baseline"]["days"] == 7 and hold["baseline"]["launches"] == 0
    line = hold["line"]
    assert "ADDENDUM 10" in line and "max_parallel: 2" in line, line
    assert "no launch in the last 7 days" in line, line
    monkeypatch.setattr(qc, "parallel_opted_in", lambda *_a: True)
    opted = S.parallel_hold(tmp_path, {})
    assert opted["held_by"] is None and "baseline" in opted and "last 7 days" in opted["line"]
