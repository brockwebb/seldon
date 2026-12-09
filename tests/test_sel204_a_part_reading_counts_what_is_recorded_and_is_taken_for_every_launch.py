"""SEL-204 (AD-037 ADDENDUM 15, AD-037-R36): a Part's CPI reading counts every Part recorded by its token count, is
taken for every launch once its session exits, and opens no huddle on a hand line.

Observed (DIAG-003, `docs/evidence/diag003/`): the station divided the shares of only the Parts written before a
`part_complete` by the session's whole token count, so of 204 groups of Parts recorded at one token count 196 got more
than one CPI; the reading was taken only if a 300 s tick fell between the Stop gate and the session's exit (76 of
1,463 launches with a Part record got a milestone); and the 0.8 hand line opened huddles no session was left to
answer. Each test below fails on the base before SEL-204 (`docs/evidence/sel204/replay.md` records the red run).
"""
from __future__ import annotations

import sys

import pytest

import seldon.commands.dispatch  # noqa: F401  (imported first: dispatch_stations alone is a circular import)
from seldon.core import stations as S
from tests import stations_scaffold as F

THREE_PARTS = "**Parts:** A 0.2, B 0.3, C 0.5."


def _scfg(p):
    return S.load_stations_config(F.config(p)["dispatch"])


def _three_parts_at_one_count(p, tokens: int) -> None:
    """FAC-163's shape: A, B and C written within seconds, at one token count."""
    for part, share in (("A", 0.2), ("B", 0.3), ("C", 0.5)):
        F.record(p, S.EVENT_PART_COMPLETE, {"part": part, "planned_share": share, "tokens": tokens})


def _project(tmp_path):
    return F.make_project(tmp_path, extra=THREE_PARTS)


# ------------------------------------------------------------------------------- (i) one reading per token count

def test_three_parts_recorded_at_one_token_count_get_one_cpi(tmp_path):
    p = _project(tmp_path)
    F.launch(p, at=F.ago(60))
    _three_parts_at_one_count(p, 500_000)
    F.gate(p)
    out = S.inspect(p, F.TASK_ID, F.events(p), _scfg(p), 300, F.emitter(p))
    ms = out["milestones"]
    assert [m["part"] for m in ms] == ["A", "B", "C"]
    # Earned is every Part complete by 500,000 tokens (1.0); actual is 500,000 / 1,000,000. One reading: 2.0.
    assert {m["cpi"] for m in ms} == {2.0}, [m["cpi"] for m in ms]
    assert {m["earned"] for m in ms} == {1.0}


def test_a_part_recorded_at_a_lower_count_earns_only_what_was_complete_by_it(tmp_path):
    p = _project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.record(p, S.EVENT_PART_COMPLETE, {"part": "A", "planned_share": 0.2, "tokens": 100_000})
    F.record(p, S.EVENT_PART_COMPLETE, {"part": "B", "planned_share": 0.3, "tokens": 400_000})
    F.record(p, S.EVENT_PART_COMPLETE, {"part": "C", "planned_share": 0.5, "tokens": 400_000})
    F.gate(p)
    ms = S.inspect(p, F.TASK_ID, F.events(p), _scfg(p), 300, F.emitter(p))["milestones"]
    by = {m["part"]: m for m in ms}
    assert by["A"]["earned"] == pytest.approx(0.2) and by["A"]["cpi"] == pytest.approx(2.0)
    assert by["B"]["earned"] == pytest.approx(1.0) and by["B"]["cpi"] == by["C"]["cpi"] == pytest.approx(2.5)


# ------------------------------------------------------------------------------- (ii) taken for every launch

def test_a_session_that_exits_right_after_its_stop_gate_has_its_milestones_before_the_merge_round(tmp_path):
    """The seam: `_run` returns only after the exit inspection, and the caller's `finish_session` (the merge round)
    follows `_run`. The session here exits at once, so no tick of `inspect_every_s` ever runs."""
    from seldon.commands import dispatch as CD
    from seldon.commands import dispatch_stations as ST
    p = _project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, 500_000)
    _three_parts_at_one_count(p, 500_000)
    gate = F.gate(p)
    assert gate["block"] is False, "the Stop gate passed: the session may end"
    assert F.events(p, S.EVENT_MILESTONE) == []
    ticks = []
    code = CD._run([sys.executable, "-c", "pass"], p, p / "logs" / "dispatch" / "run.log", "child-1",
                   inspector=lambda: ticks.append(1) or {"reap": None}, inspect_every_s=3600,
                   on_exit=lambda: ST.inspect_after_exit(p, F.config(p)["dispatch"], F.TASK_ID))
    assert code == 0 and ticks == [], "the session exited before any tick"
    ms = F.events(p, S.EVENT_MILESTONE)
    assert [m["payload"]["part"] for m in ms] == ["A", "B", "C"]


def test_both_launchers_take_the_reading_after_exit():
    """The serial holder and the worktree supervisor hand `_run` the exit inspection (`stations_live`)."""
    live = S.stations_live()
    assert live.get("exited") is True, live


def test_the_exit_inspection_waits_for_the_stations_lock_rather_than_skipping(tmp_path):
    import fcntl
    import threading
    from seldon.commands import dispatch_stations as ST
    p = _project(tmp_path)
    cfg = F.config(p)["dispatch"]
    F.launch(p, at=F.ago(60))
    _three_parts_at_one_count(p, 500_000)
    F.gate(p)
    lock = ST._lease_dir(p, cfg) / ST.STATIONS_LOCK
    lock.parent.mkdir(parents=True, exist_ok=True)
    fh = lock.open("a+")
    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
    threading.Timer(0.5, lambda: fcntl.flock(fh.fileno(), fcntl.LOCK_UN)).start()
    out = ST.inspect_after_exit(p, cfg, F.TASK_ID)
    fh.close()
    assert "skipped" not in out and len(out["milestones"]) == 3


def test_the_exit_inspection_writes_no_stop_and_reaps_nothing(tmp_path):
    """The session is gone: a stop after exit would only reclassify its finish (`dispatch_worktree`)."""
    p = _project(tmp_path)
    F.launch(p, at=F.ago(60))
    F.write_log(p, 5_000_000)
    _three_parts_at_one_count(p, 500_000)
    F.gate(p)
    out = S.inspect(p, F.TASK_ID, F.events(p), _scfg(p), 300, F.emitter(p), band=1_000_000,
                    disk=lambda: {"ok": False}, exited=True)
    assert F.events(p, S.EVENT_SESSION_STOP) == [] and out["stops"] == [] and out["reap"] is None
    assert len(out["milestones"]) == 3


def test_a_failing_exit_inspection_is_a_station_error_never_an_exception(tmp_path, monkeypatch):
    from seldon.commands import dispatch_stations as ST
    p = _project(tmp_path)
    F.launch(p, at=F.ago(60))

    def boom(*a, **k):
        raise RuntimeError("planted")
    monkeypatch.setattr(ST.S, "inspect", boom)
    out = ST.inspect_after_exit(p, F.config(p)["dispatch"], F.TASK_ID)
    assert "planted" in out["error"]
    # The scaffold's unreadable band is one `station_error`; the planted failure is the other.
    (err,) = [e for e in F.events(p, ST.EVENT_STATION_ERROR) if "planted" in e["payload"]["error"]]
    assert err["payload"]["exited"] is True


# ------------------------------------------------------------------------------- (iii) idempotent

def test_a_second_inspection_writes_nothing(tmp_path):
    from seldon.commands import dispatch_stations as ST
    p = _project(tmp_path)
    cfg = F.config(p)["dispatch"]
    F.launch(p, at=F.ago(60))
    _three_parts_at_one_count(p, 500_000)
    F.gate(p)
    ST.inspect_after_exit(p, cfg, F.TASK_ID)
    # The scaffold's `standing_band_ref` is unreadable, so each inspection records that `station_error` (SEL-158);
    # every reading the inspection answers is answered once.
    readings = (S.EVENT_MILESTONE, S.EVENT_HUDDLE, S.EVENT_SESSION_STOP, S.EVENT_SPEND_ESTIMATE_PASSED)
    before = [e for e in F.events(p) if e["event_type"] in readings]
    again = ST.inspect_after_exit(p, cfg, F.TASK_ID)
    assert again["milestones"] == [] and [e for e in F.events(p) if e["event_type"] in readings] == before
    assert len(before) == 3


# ------------------------------------------------------------------------------- (iv) no huddle on the hand line

def test_a_low_reading_is_a_row_and_opens_no_huddle(tmp_path):
    p = _project(tmp_path)
    F.launch(p, at=F.ago(60))
    # Part A's 0.2 of the estimate earned at 900,000 tokens: CPI 0.2222, far under the withdrawn 0.8.
    F.record(p, S.EVENT_PART_COMPLETE, {"part": "A", "planned_share": 0.2, "tokens": 900_000})
    F.gate(p)
    out = S.inspect(p, F.TASK_ID, F.events(p), _scfg(p), 300, F.emitter(p))
    (m,) = out["milestones"]
    assert m["cpi"] == pytest.approx(0.2 / 0.9, 1e-3) and {"cpi", "earned", "actual"} <= set(m)
    assert [h for h in F.events(p, S.EVENT_HUDDLE) if h["payload"]["opened_by"] == "cpi"] == []
    assert F.events(p, S.EVENT_SESSION_STOP) == []


def test_the_hand_line_is_withdrawn_and_a_config_that_carries_it_is_refused_by_name():
    assert "cpi_huddle_below" not in S.STATIONS_DEFAULTS
    with pytest.raises(S.StationsConfigError, match="AD-037-R36"):
        S.load_stations_config({"stations": {"cpi_huddle_below": 0.8}})


def test_seldons_own_configuration_loads():
    from pathlib import Path
    import yaml
    cfg = yaml.safe_load((Path(__file__).resolve().parents[1] / "seldon.yaml").read_text(encoding="utf-8"))
    assert "cpi_huddle_below" not in (cfg["dispatch"].get("stations") or {})
    S.load_stations_config(cfg["dispatch"])
