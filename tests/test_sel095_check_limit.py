"""SEL-095 (AD-034 ADDENDUM 23, factory DN-013 sections 4.1 to 4.5): the check limit is computed per check command
from the recorded check durations, with a look before a stop, and a check that wraps a longer ceiling is never cut
below it.

Part A (`-k "check_limit or computed_stop or nesting"`): the category, the samples (Karn), RFC 6298's point to look,
Berndt's point to stop with the n >= 20 rule, the Karn back-off, and the nesting rule for a squiddy kit pass and for
the Stop hook's own timeout. Part B (`-k limit_look`): the runner's looks, a slow printing check kept and passing, a
silent one stopped as a hang, and the rows each writes. No Neo4j, no model call.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

from seldon.core import check_limits as CL
from seldon.core import stations as Q
from seldon.core.events import make_event
from tests import stations_scaffold as SC

CFG = CL.load_config(None)
CMD = "python -m pytest tests/test_x.py -q"
HAND = 1800.0


def _gate_event(command: str, seconds: float, ts: str, **row) -> dict:
    ev = make_event("stop_gate", "cc", "accepted",
                    {"task_id": "t", "parts": [{"part": "A", "checks": [
                        {"command": command, "outcome": "pass", "exit": 0, "seconds": seconds, **row}]}]})
    ev["timestamp"] = ts
    return ev


def _ts(i: int) -> str:
    return f"2026-11-{1 + i // 24:02d}T{i % 24:02d}:00:00Z"


def _history(durations, command=CMD, repo="proj", **row) -> dict:
    return CL.store_history([_gate_event(command, d, _ts(i), **row) for i, d in enumerate(durations)], repo)


def _rfc6298(samples):
    """RFC 6298 section 2, written out independently of the module."""
    srtt, rttvar = samples[0], samples[0] / 2
    for r in samples[1:]:
        rttvar = 0.75 * rttvar + 0.25 * abs(srtt - r)
        srtt = 0.875 * srtt + 0.125 * r
    return srtt, rttvar, max(1.0, srtt + 4 * rttvar)


# ------------------------------------------------------------------------------------------- Part A

def test_check_limit_with_25_passes_is_the_computed_look_and_stop():
    durations = [100 + 7 * (i % 5) + (40 if i == 17 else 0) for i in range(25)]
    lim = CL.limit_for(CMD, repository="proj", hand_s=HAND, cfg=CFG, history=_history(durations))
    srtt, rttvar, look = _rfc6298(durations)
    assert lim["n"] == 25 and lim["basis"] == "computed"
    assert lim["srtt"] == pytest.approx(srtt, abs=1e-3) and lim["rttvar"] == pytest.approx(rttvar, abs=1e-3)
    assert lim["look_s"] == pytest.approx(look, abs=1e-3)
    # Berndt eq. 4: twice the longest passing run, and at n >= 20 it may tighten the hand limit (280 < 1,800).
    assert lim["stop_s"] == pytest.approx(2 * max(durations))
    assert lim["stop_s"] < HAND
    assert lim["category"] == "proj|check|python -m pytest <file.py> -q"


def test_check_limit_first_sample_look_is_three_times_it():
    """DN-013 section 7: after one measurement RFC 6298's look is exactly 3R."""
    lim = CL.limit_for(CMD, repository="proj", hand_s=HAND, cfg=CFG, history=_history([50.0]))
    assert lim["look_s"] == pytest.approx(150.0)


@pytest.mark.parametrize("durations, stop", [([10.0, 20.0, 30.0], HAND),          # data may not tighten the hand
                                             ([600.0, 1500.0, 1200.0], 3000.0)])  # ...but may loosen it
def test_computed_stop_below_20_samples_is_max_of_hand_and_twice_the_longest(durations, stop):
    lim = CL.limit_for(CMD, repository="proj", hand_s=HAND, cfg=CFG, history=_history(durations))
    assert lim["n"] == 3 and lim["basis"] == "hand_or_loosened"
    assert lim["stop_s"] == pytest.approx(stop)


def test_check_limit_with_no_samples_is_the_hand_limit():
    lim = CL.limit_for(CMD, repository="proj", hand_s=HAND, cfg=CFG, history={})
    assert (lim["n"], lim["look_s"], lim["stop_s"], lim["basis"]) == (0, HAND, HAND, "hand")


def test_check_limit_a_killed_or_failed_run_is_not_a_sample():
    """Karn (RFC 6298 section 3): a stopped, timed-out or failed run says nothing about how long a pass takes."""
    events = [_gate_event(CMD, 5.0, _ts(0)),
              _gate_event(CMD, 1800.0, _ts(1), timed_out=True),
              _gate_event(CMD, 900.0, _ts(2), limit_reason=CL.REASON_LIMIT_STOP, timed_out=True),
              _gate_event(CMD, 3.0, _ts(3), outcome="fail", exit=1),
              _gate_event(CMD, 7.0, _ts(4))]
    hist = CL.store_history(events, "proj")
    assert [s for _t, s, _e in hist[CL.category("proj", CMD)]["samples"]] == [5.0, 7.0]


def test_check_limit_re_gate_rows_are_samples_in_time_order():
    regate = make_event("dispatch_regated", "dispatcher", "accepted",
                        {"task_id": "t", "checks": [{"part": "A", "command": CMD, "outcome": "pass",
                                                     "seconds": 9.0}]})
    regate["timestamp"] = _ts(0)
    hist = CL.store_history([_gate_event(CMD, 4.0, _ts(1)), regate], "proj")
    assert [s for _t, s, _e in hist[CL.category("proj", CMD)]["samples"]] == [9.0, 4.0]


def test_check_limit_category_masks_paths_ids_hashes_and_dates():
    # SEL-108: a path is masked to its shape, so a node id and a file are different categories.
    a = CL.category("r", "python -m pytest tests/test_a.py -q -k 'a or b'")
    b = CL.category("r", "python -m pytest tests/test_b.py -q -k 'a or b'")
    c = CL.category("r", "python -m pytest tests/test_b.py -q -k c")
    assert a == b and a != c
    assert CL.mask_command("seldon show SEL-095 REVIEW-006-F1 3599df8e 2026-12-01 "
                           "11111111-2222-3333-4444-555555555555") == "seldon show <id> <id> <hash> <date> <id>"
    assert CL.mask_command("/opt/anaconda3/bin/python x.py --record=docs/a.yaml") == "<path> <file.py> --record=<file.yaml>"
    # No catch-all: two different commands with no paths are two categories.
    assert CL.category("r", "true") != CL.category("r", "make lint")
    assert CL.category("r", CMD) != CL.category("s", CMD)


def test_computed_stop_backs_off_after_consecutive_limit_stops():
    """RFC 6298 sections 5.5 and 5.7 (Karn): a stopped run is no sample, so the stop is doubled per limit stop since
    the last pass; a pass ends the back-off."""
    durations = [10.0] * 25
    events = [_gate_event(CMD, d, _ts(i)) for i, d in enumerate(durations)]
    cat = CL.category("proj", CMD)
    for i in (30, 31):
        ev = make_event(CL.EVENT_LIMIT_OUTCOME, "cc", "accepted", {"category": cat, "outcome": "stopped",
                                                                   "ended_at": _ts(i)})
        ev["timestamp"] = _ts(i)
        events.append(ev)
    lim = CL.limit_for(CMD, repository="proj", hand_s=HAND, cfg=CFG, history=CL.store_history(events, "proj"))
    assert lim["backed_off"] == 2 and lim["stop_s"] == pytest.approx(20.0 * 4)
    events.append(_gate_event(CMD, 10.0, _ts(40)))
    lim = CL.limit_for(CMD, repository="proj", hand_s=HAND, cfg=CFG, history=CL.store_history(events, "proj"))
    assert "backed_off" not in lim and lim["stop_s"] == pytest.approx(20.0)


def test_check_limit_stop_is_never_below_the_look():
    durations = [0.01] * 25
    lim = CL.limit_for(CMD, repository="proj", hand_s=HAND, cfg=CFG, history=_history(durations))
    assert lim["look_s"] == 1.0 and lim["stop_s"] == 1.0


def test_check_limit_config_is_named_and_validated():
    assert CFG["k"] == 4 and CFG["alpha"] == 0.125 and CFG["beta"] == 0.25 and CFG["stop_factor"] == 2
    assert CFG["min_samples"] == 20 and CFG["look_floor_s"] == 1.0 and CFG["backoff"] == 2
    for bad in ({"k": 0}, {"alpha": 1.5}, {"min_samples": 2.5}, {"backoff": 0.5}, {"nope": 1},
                {"nested_ceilings": [{"match": "(", "ceiling": "a#b"}]},
                {"nested_ceilings": [{"match": "x", "ceiling": "no-key"}]}):
        with pytest.raises(CL.CheckLimitConfigError):
            CL.load_config(bad)
    with pytest.raises(Q.StationsConfigError, match="check_limit"):
        Q.load_stations_config({"stations": {"check_limit": {"k": -1}}})
    assert Q.load_stations_config({"stations": {"check_limit": {"min_samples": 5}}})["check_limit"]["min_samples"] == 5


KIT = "python -m squiddy.kitpass record-pass --checkout ."


def _kit_tree(root: Path, ceiling=10800, ledger_rows=()) -> Path:
    (root / "squiddy").mkdir(parents=True)
    (root / "squiddy" / "kit.yaml").write_text(yaml.safe_dump({"wall_clock_ceiling_seconds": ceiling,
                                                               "pass_ledger": "kit/ledger/passes.jsonl"}))
    (root / "kit" / "ledger").mkdir(parents=True)
    (root / "kit" / "ledger" / "passes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in ledger_rows))
    return root


def _ledger_row(start: str, end: str, passed=True, kind="kit_suite_pass") -> dict:
    return {"type": kind, "ts": end, "payload": {"passed": passed, "started_utc": start, "finished_utc": end}}


def test_nesting_a_kit_pass_check_is_never_stopped_below_its_ceiling(tmp_path):
    root = _kit_tree(tmp_path / "squiddy")
    # 25 recorded passes of 60 s: the computed stop is 120 s, far below the kit pass's own 10,800 s ceiling.
    lim = CL.limit_for(KIT, repository="squiddy", hand_s=HAND, cfg=CFG, history=_history([60.0] * 25, command=KIT,
                                                                                            repo="squiddy"),
                       tree=root, primary=root)
    assert lim["basis"] == "computed"
    assert lim["stop_s"] == 10800.0
    assert lim["nested"]["ceiling_s"] == 10800.0 and lim["nested"]["raised_from_s"] == 120.0
    # With no samples the hand limit (1,800 s) is below the ceiling too: the ceiling wins.
    bare = CL.limit_for(KIT, repository="squiddy", hand_s=HAND, cfg=CFG, history={}, tree=root, primary=root)
    assert bare["stop_s"] == 10800.0


def test_nesting_the_kit_ledgers_passing_passes_are_samples(tmp_path):
    rows = [_ledger_row(f"2026-11-{d:02d}T00:00:00+00:00", f"2026-11-{d:02d}T01:00:00+00:00") for d in range(1, 21)]
    rows += [_ledger_row("2026-11-21T00:00:00+00:00", "2026-11-21T03:00:00+00:00"),
             _ledger_row("2026-11-22T00:00:00+00:00", "2026-11-22T09:00:00+00:00", passed=False),
             _ledger_row("2026-11-23T00:00:00+00:00", "2026-11-23T09:00:00+00:00", kind="kit_suite_fail")]
    root = _kit_tree(tmp_path / "squiddy", ledger_rows=rows)
    lim = CL.limit_for(KIT, repository="squiddy", hand_s=HAND, cfg=CFG, history={}, tree=root, primary=root)
    assert lim["ledger_samples"] == 21 and lim["n"] == 21
    assert lim["longest_s"] == 3 * 3600 and lim["stop_s"] == 6 * 3600


def test_nesting_a_ledger_pass_the_checks_own_sample_spans_is_not_counted_twice(tmp_path):
    rows = [_ledger_row("2026-11-01T00:00:10+00:00", "2026-11-01T00:59:50+00:00")]
    root = _kit_tree(tmp_path / "squiddy", ledger_rows=rows)
    hist = _history([3600.0], command=KIT, repo="squiddy", started_at="2026-11-01T00:00:00Z",
                    ended_at="2026-11-01T01:00:00Z")
    lim = CL.limit_for(KIT, repository="squiddy", hand_s=HAND, cfg=CFG, history=hist, tree=root, primary=root)
    assert lim["ledger_samples"] == 0 and lim["n"] == 1


@pytest.mark.parametrize("command, nested", [(KIT, True), ("squiddy kit record-pass --checkout .", True),
                                             (".venv/bin/python -m squiddy.kitpass record-pass", True),
                                             ("python -m squiddy.kitpass check", False),
                                             ("grep -q record-pass squiddy/kitpass.py", False)])
def test_nesting_the_default_names_the_kit_pass_and_nothing_else(command, nested):
    assert (CL.nested_for(command, CFG) is not None) is nested


def test_nesting_an_unreadable_ceiling_is_recorded_not_ignored(tmp_path):
    root = tmp_path / "squiddy"
    (root / "squiddy").mkdir(parents=True)
    (root / "squiddy" / "kit.yaml").write_text("pass_ledger: x.jsonl\n")
    lim = CL.limit_for(KIT, repository="squiddy", hand_s=HAND, cfg=CFG, history={}, tree=root, primary=root)
    assert "wall_clock_ceiling_seconds" in lim["nested_error"]


def test_nesting_the_stop_hook_limit_is_raised_to_the_sum_of_its_checks_stops():
    lim = CL.stop_hook_limit(3600, [("a", 10800.0), ("b", 1800.0)], gate_s=2880)
    assert lim["raised"] and lim["timeout_s"] == 15480 and lim["required_s"] == 15480
    assert "raised to 15480" in lim["reason"]
    same = CL.stop_hook_limit(3600, [("a", 10.0)])
    assert not same["raised"] and same["timeout_s"] == 3600 and "reason" not in same


def test_nesting_a_kit_pass_task_launches_with_a_raised_stop_hook(tmp_path):
    """The launch settings carry the raised timeout, and the raise is recorded with its reason."""
    from seldon.commands import dispatch as S
    from seldon.core.dispatch import load_dispatch_config
    p = SC.make_project(tmp_path, check_b=KIT)
    _kit_tree(p)
    cfg = load_dispatch_config(p)
    hook_limit = S._stop_hook_limit(p, cfg, f"cc_tasks/{SC.STEM}.md")
    assert hook_limit["raised"] and hook_limit["timeout_s"] >= 10800 + 1800
    settings = S._session_settings(p, cfg, hook_limit)
    assert settings["hooks"]["Stop"][0]["hooks"][0]["timeout"] == hook_limit["timeout_s"]
    S._emit_hook_limit(p, "sess", SC.TASK_ID, hook_limit)
    raised = SC.events(p, S.EVENT_STOP_HOOK_LIMIT_RAISED)
    assert len(raised) == 1 and raised[0]["payload"]["reason"].startswith("stop_gate_timeout_s 3600 s is below")
    # Without the hook limit the settings are as before (the configured timeout).
    assert S._session_settings(p, cfg)["hooks"]["Stop"][0]["hooks"][0]["timeout"] == 3600


def test_check_limit_the_stop_gate_runs_each_check_under_its_computed_limit(tmp_path):
    p = SC.make_project(tmp_path)
    SC.launch(p)
    SC.record(p, Q.EVENT_PART_COMPLETE, {"part": "A", "planned_share": 0.5, "tokens": 1})
    seen = []

    def run(command, cwd, timeout_s, **kw):
        seen.append(kw.get("limit"))
        return {"command": command, "outcome": "pass", "exit": 0, "seconds": 0.1, "tail": ""}
    SC.gate(p, run=run)
    assert seen and seen[0]["category"] == CL.category("proj", SC.PASS) and seen[0]["stop_s"] == HAND


# ------------------------------------------------------------------------------------------- Part B

PY = sys.executable


def _limit(look=0.5, stop=4.0, gap=None, command="c") -> dict:
    return {"name": CL.LIMIT_NAME, "kind": "check", "category": f"proj|check|{command}", "n": 3, "srtt": 0.1,
            "rttvar": 0.05, "basis": "hand_or_loosened", "look_s": look, "stop_s": stop,
            "gap_stop_s": stop if gap is None else gap, "backoff": 2}


def _rows():
    rows = []
    return rows, (lambda t, p: rows.append((t, p)))


def test_limit_look_a_slow_check_that_prints_is_kept_and_passes(tmp_path):
    rows, on_look = _rows()
    cmd = f"{PY} -c \"import time\nfor i in range(12): print(i, flush=True); time.sleep(0.15)\""
    r = Q.run_check(cmd, tmp_path, 1, limit=_limit(look=0.4, stop=6.0, gap=1.0), on_look=on_look)
    assert r["outcome"] == "pass" and r["exit"] == 0 and "limit_reason" not in r
    looks = [p for t, p in rows if t == CL.EVENT_LIMIT_LOOK]
    assert looks and all(p["verdict"] == "moving" and p["action"] == "kept_waiting" for p in looks)
    # The back-off: each look comes after twice the previous wait (0.4 s, then 0.8 s more).
    assert looks[0]["elapsed_s"] == pytest.approx(0.4, abs=0.3)
    first = looks[0]
    for key in ("at", "repository", "kind", "category", "limit", "site", "elapsed_s", "look_s", "stop_s", "n",
                "srtt", "rttvar", "pid", "alive", "last_output_age_s", "last_output_line", "load1"):
        assert key in first, key
    assert first["site"].startswith("seldon/core/stations.py:")
    outcome = [p for t, p in rows if t == CL.EVENT_LIMIT_OUTCOME]
    assert len(outcome) == 1 and outcome[0]["outcome"] == "passed" and outcome[0]["seconds"] >= 1.5
    assert outcome[0]["looks"] == len(looks)


def test_limit_look_a_silent_check_is_stopped_as_a_hang(tmp_path):
    rows, on_look = _rows()
    r = Q.run_check(f"{PY} -c \"import time; time.sleep(60)\"", tmp_path, 1,
                    limit=_limit(look=0.3, stop=30.0, gap=1.0), on_look=on_look)
    assert r["outcome"] == "fail" and r["exit"] is None and r["timed_out"]
    assert r["limit_reason"] == CL.REASON_LIMIT_HANG and r["seconds"] < 10
    assert "limit_hang" in r["tail"]
    looks = [p for t, p in rows if t == CL.EVENT_LIMIT_LOOK]
    assert looks[-1]["verdict"] == "not_moving" and looks[-1]["action"] == "stopped"
    assert looks[-1]["reason"] == "limit_hang"
    assert all(p["action"] == "kept_waiting" for p in looks[:-1])
    outcome = [p for t, p in rows if t == CL.EVENT_LIMIT_OUTCOME]
    assert outcome[0]["outcome"] == "stopped" and outcome[0]["reason"] == "limit_hang"


def test_limit_look_a_check_still_moving_at_its_stop_is_stopped_as_slow(tmp_path):
    rows, on_look = _rows()
    cmd = f"{PY} -c \"import time\nwhile True: print('x', flush=True); time.sleep(0.1)\""
    r = Q.run_check(cmd, tmp_path, 1, limit=_limit(look=0.3, stop=1.5), on_look=on_look)
    assert r["limit_reason"] == CL.REASON_LIMIT_STOP and r["outcome"] == "fail"
    assert [p for t, p in rows if t == CL.EVENT_LIMIT_LOOK][-1]["verdict"] == "moving"


def test_limit_look_a_stop_repeats_its_fingerprint_so_no_progress_still_fires(tmp_path):
    """LOOP-001: two rounds whose check hits the same limit made no progress; the tail's seconds are not read."""
    cmd = f"{PY} -c \"import time; time.sleep(60)\""
    a = Q.run_check(cmd, tmp_path, 1, limit=_limit(look=0.2, stop=0.6))
    b = Q.run_check(cmd, tmp_path, 1, limit=_limit(look=0.2, stop=0.6))
    assert a["output_sha256"] == b["output_sha256"]


def test_limit_look_a_check_that_ends_before_its_look_writes_no_rows(tmp_path):
    rows, on_look = _rows()
    r = Q.run_check(f"{PY} -c \"print('hi')\"", tmp_path, 1, limit=_limit(look=20.0, stop=40.0), on_look=on_look)
    assert r["outcome"] == "pass" and rows == [] and "looks" not in r


def test_limit_look_a_streamed_check_logs_its_lines_and_its_stop(tmp_path):
    log = tmp_path / "gate.log"
    r = Q.run_check(f"{PY} -c \"import time; print('a', flush=True); time.sleep(60)\"", tmp_path, 1,
                    limit=_limit(look=0.3, stop=30.0, gap=0.8), stream_to=log)
    text = log.read_text()
    assert r["limit_reason"] == "limit_hang" and "a\n" in text and text.rstrip().endswith("EXIT=limit_hang")


def test_limit_look_the_stop_gate_writes_its_rows_to_the_event_store(tmp_path):
    # One line: a `check:` is one line of the task file.
    slow = f"{PY} -c \"import time; [print(i, flush=True) or time.sleep(0.15) for i in range(6)]\""
    p = SC.make_project(tmp_path, check_a=slow, stations={"check_limit": {"look_floor_s": 0.1}})
    # One recorded pass of 0.1 s: the look is 3 x 0.1 = 0.3 s, the stop the hand limit (n < 20).
    from seldon.core.events import append_event
    append_event(p, _gate_event(slow, 0.1, "2026-11-01T00:00:00Z"))
    SC.launch(p)
    SC.record(p, Q.EVENT_PART_COMPLETE, {"part": "A", "planned_share": 0.5, "tokens": 1})
    from seldon.core.dispatch import load_dispatch_config
    evs = SC.events(p)
    out = Q.stop_gate(p, Q.last_launch(evs, SC.TASK_ID), evs, Q.load_stations_config(load_dispatch_config(p)),
                      p, None, emit=SC.emitter(p))
    assert out["record"]["verdict"] == "pass"
    looks = SC.events(p, CL.EVENT_LIMIT_LOOK)
    assert looks and looks[0]["payload"]["task_id"] == SC.TASK_ID and looks[0]["payload"]["part"] == "A"
    assert looks[0]["payload"]["call_site"] == "stop_gate" and looks[0]["payload"]["look_s"] == pytest.approx(0.3)
    outcome = SC.events(p, CL.EVENT_LIMIT_OUTCOME)
    assert len(outcome) == 1 and outcome[0]["payload"]["outcome"] == "passed"
    # The pass is the category's next sample.
    hist = CL.store_history(SC.events(p) + [make_event("stop_gate", "cc", "accepted", out["record"])], "proj")
    assert len(hist[CL.category("proj", slow)]["samples"]) == 2
