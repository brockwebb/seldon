"""SEL-144 (AD-034-R55, AD-034 ADDENDUM 31): the merge round's own `gate_record` pass runs under the computed check
limit the Stop gate uses for the same command, and is stopped as `stalled` when it makes no progress.

`cc_tasks/2026-12-04_SEL-144_filing_16479e62_is_answered_the_merge_rounds_gate_record_pass_takes_the_computed_limit_and_stops_on_a_stall.md`,
answering factory filing 16479e62: `gate_record.run` was bounded by the hand-set `timeout_s` alone (squiddy re-derived it
six times) and had no stall check, so a hung pass held the round for the whole of it.

Short synthetic commands and seconds-scale config; no Neo4j, no real kit.
"""
from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path

import pytest

from seldon.core import check_limits as CL
from seldon.core import gate_record as GR
from seldon.core import stations as Q

PY = shlex.quote(sys.executable)
LEDGER = "ledger/passes.jsonl"


def _decl(command: str, **extra) -> dict:
    return GR.parse({"command": command, "ledger": LEDGER, "commit_field": "payload.commit",
                     "pass_field": "payload.passed", "timeout_s": 1, **extra})


def _py(program: str) -> str:
    """A `python -u -c` command (one line; statements joined by `;`)."""
    return f"{PY} -u -c {shlex.quote(program)}"


#: Prints a distinct line every 0.2 s for `n` lines, then exits 0.
def _printing(n: int) -> str:
    return _py(f"import time\nfor i in range({n}):\n    print('test', i, 'done', flush=True); time.sleep(0.2)")


def _stop_gate_event(command: str, seconds: float, ts: str) -> dict:
    """A Stop-gate record carrying one passing run of `command` (the history `check_limits.store_history` reads)."""
    return {"event_type": "stop_gate", "timestamp": ts,
            "payload": {"parts": [{"checks": [{"command": command, "outcome": "pass", "seconds": seconds,
                                                "started_at": ts, "ended_at": ts}]}]}}


def _limit(tmp_path: Path, decl: dict, events: list) -> dict:
    return GR.pass_limit(tmp_path, decl, check_limit=CL.load_config(None), events=events, tree=tmp_path)


def _run(tmp_path: Path, decl: dict, events: list, **kw) -> dict:
    return GR.run(tmp_path, decl, limit=_limit(tmp_path, decl, events),
                  volatile=Q.STATIONS_DEFAULTS["no_progress_volatile"], **kw)


# ══════════════════════════════════════════════════════════════════════════════
# The limit: the Stop gate's computation over the command's recorded runs
# ══════════════════════════════════════════════════════════════════════════════

def test_with_history_above_timeout_s_a_pass_longer_than_timeout_s_and_under_the_limit_passes(tmp_path):
    cmd = _printing(10)                      # about 2 s, printing all along
    decl = _decl(cmd, timeout_s=1, stall_s=5)
    events = [_stop_gate_event(cmd, 2.5, f"2026-12-0{d}T00:00:00Z") for d in (1, 2, 3)]
    lim = _limit(tmp_path, decl, events)
    assert lim["n"] == 3 and lim["stop_s"] >= 5.0, lim   # >= max(hand 1, 2 x 2.5): the data loosens it
    assert lim["stop_s"] > decl["timeout_s"]
    row = _run(tmp_path, decl, events)
    assert row["outcome"] == "pass", row
    assert row["seconds"] > decl["timeout_s"], "it ran longer than the hand number and was not stopped at it"
    assert row["limit"]["hand_s"] == decl["timeout_s"]


def test_with_no_history_timeout_s_bounds_the_pass_exactly_as_before(tmp_path):
    cmd = _printing(30)                      # about 6 s, printing all along
    decl = _decl(cmd, timeout_s=1, stall_s=5)
    lim = _limit(tmp_path, decl, [])
    assert lim["n"] == 0 and lim["basis"] == "hand" and lim["stop_s"] == decl["timeout_s"], lim
    row = _run(tmp_path, decl, [])
    assert row["outcome"] == "fail" and row.get("timed_out") is True, row
    assert row["limit_reason"] == CL.REASON_LIMIT_STOP
    assert row["seconds"] < 3, "stopped at timeout_s, not at the end of the command"


def test_the_limit_reads_only_the_same_commands_history_in_this_repository(tmp_path):
    cmd = _printing(3)
    decl = _decl(cmd, timeout_s=1)
    other = [_stop_gate_event(_py("print(1)"), 50.0, "2026-12-01T00:00:00Z")]
    assert _limit(tmp_path, decl, other)["n"] == 0


def test_the_round_limit_is_the_stop_gates_limit_with_the_stall_interval_as_its_gap_stop(tmp_path):
    cmd = _printing(3)
    decl = _decl(cmd, timeout_s=7, stall_s=3)
    events = [_stop_gate_event(cmd, 2.0, "2026-12-01T00:00:00Z")]
    cfg = CL.load_config(None)
    stop_gate = CL.limit_for(cmd, repository=CL.repository_of(tmp_path), hand_s=7, cfg=cfg,
                             history=CL.store_history(events, CL.repository_of(tmp_path)), tree=tmp_path,
                             primary=tmp_path)
    lim = _limit(tmp_path, decl, events)
    for k in ("category", "n", "look_s", "stop_s", "basis"):
        assert lim[k] == stop_gate[k], k
    assert lim["gap_stop_s"] == 3 and lim["gap_basis"] == GR.STALL_KEY


# ══════════════════════════════════════════════════════════════════════════════
# The stall bound
# ══════════════════════════════════════════════════════════════════════════════

def test_a_pass_that_prints_nothing_for_longer_than_the_stall_interval_is_stopped_as_stalled(tmp_path):
    cmd = _py("import time; print('started', flush=True); time.sleep(20)")
    decl = _decl(cmd, timeout_s=30, stall_s=1)
    row = _run(tmp_path, decl, [])
    assert row["outcome"] == GR.OUTCOME_STALLED, row
    assert row["seconds"] < 6, "stopped by the stall bound, not left to the 30 s wall clock"
    assert row["limit_reason"] == CL.REASON_LIMIT_HANG
    assert f"{GR.STALL_KEY} = 1" in row["tail"], row["tail"]
    assert GR.summary(row)["outcome"] == GR.OUTCOME_STALLED


def test_a_pass_that_keeps_printing_is_not_stopped_by_the_stall_bound(tmp_path):
    cmd = _printing(15)                      # about 3 s, a new line every 0.2 s
    decl = _decl(cmd, timeout_s=30, stall_s=1)
    row = _run(tmp_path, decl, [])
    assert row["outcome"] == "pass", row


def test_a_heartbeat_that_repeats_the_same_count_is_not_progress(tmp_path):
    # squiddy's kit pass prints `97/3659 tests, 0 failed so far, 242s elapsed` on a timer: with its durations masked
    # (the stations' `no_progress_volatile`) a repeated line says nothing moved.
    cmd = _py("import time\nfor i in range(100):\n    print(f'97/3659 tests, {i}s elapsed', flush=True); "
              "time.sleep(0.2)")
    decl = _decl(cmd, timeout_s=30, stall_s=1)
    row = _run(tmp_path, decl, [])
    assert row["outcome"] == GR.OUTCOME_STALLED, row
    assert row["seconds"] < 6


def test_a_declared_progress_file_that_keeps_changing_is_progress(tmp_path):
    prog = tmp_path / "progress.txt"
    cmd = _py(f"import time\nfor i in range(12):\n    open({str(prog)!r}, 'a').write(str(i)); time.sleep(0.25)")
    decl = _decl(cmd, timeout_s=30, stall_s=1, progress_paths=["progress.txt"])
    row = _run(tmp_path, decl, [])
    assert row["outcome"] == "pass", row


def test_the_stall_interval_is_config_with_a_stated_default(tmp_path):
    decl = _decl("x")
    assert decl["stall_s"] == GR.GATE_RECORD_DEFAULTS["stall_s"]
    assert decl["progress_paths"] == []
    assert GR.parse(decl) == decl, "idempotent"
    for bad in (0, -1, True, "600"):
        with pytest.raises(GR.GateRecordError, match="stall_s"):
            _decl("x", stall_s=bad)
    with pytest.raises(GR.GateRecordError, match="progress_paths"):
        _decl("x", progress_paths=["/abs"])


def test_without_a_limit_run_is_todays_timeout_only_pass(tmp_path):
    # A caller that passes no limit (none in seldon now) gets the configured wall clock, as before SEL-144.
    row = GR.run(tmp_path, _decl(_py("import time; time.sleep(5)"), timeout_s=1))
    assert row["outcome"] == "fail" and row.get("timed_out") and "limit" not in row


# ══════════════════════════════════════════════════════════════════════════════
# The merge round passes the limit
# ══════════════════════════════════════════════════════════════════════════════

def test_record_pass_runs_the_command_under_the_computed_limit_and_records_the_looks(tmp_path, monkeypatch):
    from seldon.commands import dispatch_worktree as W
    from tests.dispatch_scaffold import make_project
    from seldon.core import dispatch as D

    cmd = _printing(3)
    p = make_project(tmp_path, dispatch_extra={"gate_record": {
        "command": cmd, "ledger": LEDGER, "commit_field": "payload.commit", "pass_field": "payload.passed",
        "timeout_s": 1, "stall_s": 4}})
    cfg = D.load_dispatch_config(p)
    events = [_stop_gate_event(cmd, 3.0, "2026-12-01T00:00:00Z")]
    monkeypatch.setattr("seldon.core.events.read_events", lambda *_a, **_k: events)
    emitted, seen = [], {}
    monkeypatch.setattr(W.S, "_emit", lambda _p, _s, t, payload: emitted.append((t, payload)))
    real_run = GR.run

    def spy(wt, decl, **kw):
        seen.update(kw)
        return real_run(wt, decl, **kw)
    monkeypatch.setattr(GR, "run", spy)
    tip = W.WT.rev(p, "HEAD")
    payload = W.record_pass(p, cfg, p, tip, cfg["gate_record"], "task-sel144", None, stem="sel144")
    lim = seen["limit"]
    assert lim["hand_s"] == 1 and lim["n"] == 1 and lim["stop_s"] >= 6.0, lim
    assert lim["gap_stop_s"] == 4
    assert payload["gate"]["outcome"] == "pass"
    assert payload["gate"]["limit"]["stop_s"] == lim["stop_s"]
    recorded = [t for t, _ in emitted]
    assert GR.EVENT_RECORDED in recorded
    looks = [pl for t, pl in emitted if t in (CL.EVENT_LIMIT_LOOK, CL.EVENT_LIMIT_OUTCOME)]
    assert all(pl.get("call_site") == GR.CALL_SITE and pl.get("task_id") == "task-sel144" for pl in looks)
    json.dumps(payload)                      # the event payload stays serialisable
