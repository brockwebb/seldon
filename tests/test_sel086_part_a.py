"""SEL-086 Part A: REVIEW-007 F-01 and F-03 to F-07.

* F-01: `live_launches` did not read the serial pass's own lease, so a serially launched session whose task left
  `in_progress` while it still ran was named stale and reserved nothing.
* F-03: above `PARALLEL_FIRST_MAX` with only a first opt-in, `_pass` launches nothing, and the hold line never said so.
* F-04: `parse_baseline_words` accepted a baseline over any window.
* F-05: an undated or malformed reading sorted first on `""` and pinned the cap at `PARALLEL_FIRST_MAX`.
* F-06: the prefix-constant test read source text; it now drives `_finish_merged_unreturned`.
* F-07: the F-09 measurement script named the store by a literal.

Each test failed on the code before SEL-086 (the RESULT records the red run).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import qc
from seldon.core import stations as Q

ROOT = Path(__file__).resolve().parents[1]
T0 = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
CFG = {"standing_band_ref": "x", "branch": "main", "disk_need_factor": 2, "lease_file": ".seldon/dispatch.lock"}


def _ts(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _launch(tid: str, need: int) -> dict:
    return {"event_type": D.EVENT_LAUNCHED, "timestamp": _ts(T0),
            "payload": {"task_id": tid, "criteria": {"c12": {"need_bytes": need, "free_bytes": 10 ** 12, "ok": True}}}}


def _harness(monkeypatch, events):
    monkeypatch.setattr(D, "resolve_standing_band", lambda *_a: 1)
    monkeypatch.setattr(S, "_premise_holds", lambda *_a: {})
    monkeypatch.setattr(S, "_launch_holds", lambda *_a: {})
    monkeypatch.setattr(D, "union_state", lambda *_a: {"ok": True})
    monkeypatch.setattr(S, "_cross_waits", lambda *_a: {})
    monkeypatch.setattr(S, "_ooda_waits", lambda *_a: {})
    # No dispatcher claim in flight (the serial session's task has left `in_progress`) and no worktree lease (a
    # serial launch writes none): the pass lease is the only record of the running session.
    monkeypatch.setattr(S, "_claims_in_flight", lambda *_a: [])
    monkeypatch.setattr(D, "worktree_leases", lambda *_a: [])
    import seldon.core.events as E
    monkeypatch.setattr(E, "read_events", lambda *_a: list(events))
    monkeypatch.setattr(D, "tree_bytes", lambda *_a: 1_000)
    monkeypatch.setenv(D.DISK_FREE_ENV, "5000")

    def fake_evaluate(project_dir, task, cfg, *_a, disk_reserved=None, disk_stale=None, **_kw):
        c12 = D.disk_state(project_dir, cfg, worktree=True, reserved_bytes=disk_reserved, reserved_stale=disk_stale)
        return {"task_id": task["artifact_id"], "name": task.get("name"), "created_at": "", "candidate": True,
                "eligible": c12["ok"], "failed": [] if c12["ok"] else ["c12"], "criteria": {"c12": c12}}
    monkeypatch.setattr(D, "evaluate", fake_evaluate)
    monkeypatch.setattr(D, "fifo", lambda rows, _lane, first=(), fixes=(): rows)


def _pass_lease(project_dir: Path, pid: int, task: str) -> None:
    path = D.config_path(project_dir, CFG["lease_file"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"holder": D.holder_id(pid), "pid": pid, "task": task}), encoding="utf-8")


def _dead_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


# ============================================================ F-01: the serial launch keeps its reservation

def test_sel086_a_serial_launch_named_by_a_live_pass_lease_reserves_its_need_and_is_not_stale(monkeypatch, tmp_path):
    _harness(monkeypatch, [_launch("serial", 3_500)])
    _pass_lease(tmp_path, os.getpid(), "serial")
    assert "serial" in S.live_launches(tmp_path, CFG, None, None)
    _band, (row,) = S.evaluate_queue(tmp_path, CFG, None, None, {}, None, {}, lane_running=[],
                                     tasks=[{"artifact_id": "lane", "name": "OODA-1"}])
    c12 = row["criteria"]["c12"]
    assert c12["reserved_bytes"] == 3_500 and not c12.get("reserved_stale"), c12
    assert row["eligible"] is False, "5,000 free less 3,500 leaves 1,500 for a launch that needs 2,000"


def test_sel086_a_pass_lease_whose_holder_is_gone_keeps_nothing_live(monkeypatch, tmp_path):
    _harness(monkeypatch, [_launch("serial", 3_500)])
    _pass_lease(tmp_path, _dead_pid(), "serial")
    assert "serial" not in S.live_launches(tmp_path, CFG, None, None)
    _band, (row,) = S.evaluate_queue(tmp_path, CFG, None, None, {}, None, {}, tasks=[{"artifact_id": "t"}])
    assert row["criteria"]["c12"]["reserved_stale"] == ["serial"] and row["eligible"], row["criteria"]["c12"]


# ============================================================ R9 readings

def _rec(rid, statement, date):
    data = {"rationale": {"anchor": "AD-037-R9"}, "scope": ["proj"], "statement": statement, "date": date}
    return SimpleNamespace(id=rid, status="accepted", get=data.get)


def _line(**kw):
    b = {"days": 7, "launches": 40, "wait_h_median": 3.4, "wait_h_p80": 6.1, "over_24h": 2, "merged": 30,
         "merge_blocked": 3, "blocks_per_finish": 3 / 33, **kw}
    return qc.baseline_words(b)


def _yaml(tmp_path, n):
    p = tmp_path / "proj" / "seldon.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump({"dispatch": {"enabled": True, "max_parallel": n}}), encoding="utf-8")
    return p


# ============================================================ F-03: the first_max hold says what the pass does

def test_sel086_above_the_first_max_with_only_an_opt_in_the_pass_launches_nothing_and_says_so(monkeypatch, tmp_path,
                                                                                               capsys):
    proj = tmp_path / "proj"
    proj.mkdir()
    monkeypatch.setattr(Q, "stations_live", lambda: {"a": True, "b": True, "c": True, "d": True, "worktree": True,
                                                     "all": True})
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [_rec("proj:OPT-1", _line(), "2026-12-01")])
    emitted = []
    monkeypatch.setattr(S, "_emit", lambda _p, _s, kind, payload: emitted.append((kind, payload)))
    launched = []
    monkeypatch.setattr(W, "pass_parallel", lambda *a, **k: launched.append(a))
    config = {"dispatch": {"max_parallel": 3}}
    S._pass(proj, config, None, None, {}, "s1", {"max_parallel": 3}, None, False)
    # SEL-113 (AD-037-R9 as amended): the held pass runs at one lane rather than launching nothing, and says so.
    assert [a[6]["max_parallel"] for a in launched] == [1], "the pass runs at one lane"
    (kind, payload), = emitted
    assert kind == qc.EVENT_PARALLEL_HELD_TO_ONE and D.EVENT_REFUSED != kind
    assert payload["held_by"] == "first_max"
    err = capsys.readouterr().err
    assert "held to one lane" in err and f"max_parallel is at most {qc.PARALLEL_FIRST_MAX}" in err, err
    assert "comparison record" in err, err


# ============================================================ F-04: the window is the 7 days R9 fixes

def test_sel086_a_baseline_over_another_window_opts_nothing_in_and_is_named(tmp_path):
    one_day = _rec("proj:OPT-1", _line(days=1), "2026-12-01")
    assert qc.parse_baseline_words(_line(days=1))["days"] == 1, "the line is read; its window is judged by the reader"
    assert qc.parallel_opt_ins([one_day]) == set()
    readings = qc.parallel_readings([one_day])
    assert qc.parallel_cap(readings["proj"]) == qc.MAX_PARALLEL_DEFAULT
    findings = qc.parallel_findings(_yaml(tmp_path, 1), readings)
    assert len(findings) == 1 and "proj:OPT-1" in findings[0] and "1 days" in findings[0], findings
    assert f"{qc.PARALLEL_BASELINE_DAYS} days" in findings[0], findings
    # a 7-day line beside it still opts in, and only the 1-day record is named
    seven = _rec("proj:OPT-2", _line(), "2026-12-02")
    assert qc.parallel_opt_ins([one_day, seven]) == {"proj"}
    (named,) = qc.parallel_findings(_yaml(tmp_path, 2), qc.parallel_readings([one_day, seven]))
    assert "proj:OPT-1" in named and "proj:OPT-2" not in named, named


def test_sel086_a_comparison_over_another_window_does_not_lift_the_cap(tmp_path):
    opt_in = _rec("proj:OPT-1", _line(), "2026-12-01")
    short = _rec("proj:OPT-2", _line(days=3), "2026-12-08")
    assert qc.parallel_cap(qc.parallel_readings([opt_in, short])["proj"]) == qc.PARALLEL_FIRST_MAX


# ============================================================ F-05: an undated reading is named, not sorted first

def test_sel086_an_undated_record_beside_an_opt_in_and_a_comparison_leaves_the_cap_lifted_and_is_named(tmp_path):
    opt_in = _rec("proj:OPT-1", _line(), "2026-12-01")
    late = _rec("proj:OPT-2", _line(merge_blocked=1), "2026-12-08")
    for bad in (_rec("proj:OPT-0", _line(), None), _rec("proj:OPT-0", _line(), "last tuesday")):
        readings = qc.parallel_readings([bad, opt_in, late])
        assert qc.parallel_cap(readings["proj"]) is None, readings
        (finding,) = qc.parallel_findings(_yaml(tmp_path, 3), readings)
        assert "proj:OPT-0" in finding and "date" in finding, finding


def test_sel086_an_undated_record_alone_opts_nothing_in():
    assert qc.parallel_opt_ins([_rec("proj:OPT-0", _line(), "")]) == set()


# ============================================================ F-06: the stored block reason, not the source text

def test_sel086_the_unfiled_block_reason_stored_starts_with_the_prefix_and_return_unfiled(monkeypatch, tmp_path):
    from seldon.core.returns import RETURN_UNFILED
    blocked = []
    monkeypatch.setattr(W, "update_artifact", lambda **_kw: None)
    monkeypatch.setattr(S, "_block", lambda *a, reason: blocked.append(reason))
    monkeypatch.setattr(S, "_state_of", lambda *_a: "blocked")
    monkeypatch.setattr(S, "_emit", lambda *_a: None)
    monkeypatch.setattr(S, "_notify", lambda *_a, **_k: None)
    monkeypatch.setattr(S, "_record_and_push", lambda *_a: None)
    monkeypatch.setattr(W, "sweep", lambda *_a: None)
    finish = {"task_id": "t1", "exit_code": 0, "log_path": "l.log", "source_file": "cc_tasks/a.md"}
    W._finish_merged_unreturned(tmp_path, {}, None, None, {}, "s1", {}, finish, "SEL-1", {"commit": "c"},
                                "in_progress", f"{RETURN_UNFILED}: no task in other/cc_tasks/ answers it")
    (reason,) = blocked
    assert reason.startswith(f"{D.BLOCK_REASON_PREFIX}{RETURN_UNFILED}"), reason
    assert "no task in other/cc_tasks/ answers it" in reason


# ============================================================ F-07: the store's one name

def test_sel086_the_measurement_script_reads_the_stores_name_from_seldon_core_events(tmp_path):
    from seldon.core.events import EVENTS_FILENAME
    script = ROOT / "scripts" / "sel083_measure_read_events.py"
    assert '"seldon_events.jsonl"' not in script.read_text(encoding="utf-8")
    (tmp_path / EVENTS_FILENAME).write_text("", encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    out = subprocess.run([sys.executable, str(script), str(tmp_path), "1"], capture_output=True, text=True, env=env,
                         check=False)
    assert out.returncode == 0, out.stderr
    assert EVENTS_FILENAME in out.stdout
