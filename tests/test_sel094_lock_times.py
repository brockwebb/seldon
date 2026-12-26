"""SEL-094 Part B: the dispatcher's locks record their waits and holds.

`cc_tasks/2026-12-01_sel_094_each_gate_run_keeps_every_test_s_duration_the_machine_s_load_a.md` Part B. The merge
lock (`dispatch_worktree._pass_lease`, the pass lease taken waiting), the pass lease (a pass's `Lease`) and the
worktree lease (the supervisor's `Lease`) each append `requested`, `acquired` (or `refused`) and `released` rows to
the dispatcher's lock journal, with who asked: enough to compute a wait and a hold per lock. No timeout changes.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

from seldon.core import dispatch as D


def _rows(journal: Path) -> list:
    return [json.loads(x) for x in journal.read_text().splitlines() if x.strip()]


def _at(row: dict) -> datetime:
    return datetime.fromisoformat(row["at"].replace("Z", "+00:00"))


def _hold_in_child(path: Path, seconds: float) -> subprocess.Popen:
    """Another process holding the lease's flock for `seconds`, as a pass or a supervisor would."""
    code = (f"import sys, time, pathlib\nsys.path.insert(0, {str(Path(D.__file__).parents[2])!r})\n"
            f"from seldon.core import dispatch as D\n"
            f"with D.Lease(pathlib.Path({str(path)!r})):\n"
            f"    print('held', flush=True)\n    time.sleep({seconds})\n")
    proc = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    assert proc.stdout.readline().strip() == "held"
    return proc


def test_lease_hold_is_journaled_requested_acquired_released_with_its_holder(tmp_path):
    path, journal = tmp_path / ".seldon" / "dispatch.lock", tmp_path / ".seldon" / D.LOCK_JOURNAL_FILE
    with D.Lease(path, kind=D.LOCK_PASS_LEASE, journal=journal):
        time.sleep(0.2)
    rows = _rows(journal)
    assert [r["event"] for r in rows] == ["requested", "acquired", "released"]
    assert {r["lock"] for r in rows} == {"pass_lease"} and len({r["request_id"] for r in rows}) == 1
    assert {r["holder"] for r in rows} == {D.holder_id()} and rows[0]["path"] == str(path)
    assert _at(rows[0]) <= _at(rows[1]) <= _at(rows[2])
    assert rows[1]["waited_s"] >= 0 and rows[2]["held_s"] >= 0.2


def test_lock_wait_of_a_waiting_acquire_is_journaled_once_with_the_time_waited(tmp_path):
    path, journal = tmp_path / "dispatch.lock", tmp_path / D.LOCK_JOURNAL_FILE
    holder = _hold_in_child(path, 1.5)
    try:
        lease = D.acquire_waiting(path, 30, poll_s=0.1, kind=D.LOCK_MERGE, journal=journal)
        lease.__exit__(None, None, None)
    finally:
        holder.wait()
    rows = _rows(journal)
    assert [r["event"] for r in rows] == ["requested", "acquired", "released"], rows
    assert {r["lock"] for r in rows} == {"merge_lock"}
    assert rows[1]["waited_s"] >= 1.0, rows[1]
    assert rows[1]["waited_s"] == pytest.approx((_at(rows[1]) - _at(rows[0])).total_seconds(), abs=0.05)


def test_lock_wait_that_runs_out_is_journaled_refused_naming_the_holder(tmp_path):
    path, journal = tmp_path / "dispatch.lock", tmp_path / D.LOCK_JOURNAL_FILE
    holder = _hold_in_child(path, 3)
    try:
        with pytest.raises(D.LeaseHeld):
            D.acquire_waiting(path, 0.5, poll_s=0.1, kind=D.LOCK_MERGE, journal=journal)
    finally:
        holder.wait()
    rows = _rows(journal)
    assert [r["event"] for r in rows] == ["requested", "refused"]
    assert rows[1]["held_by"] and rows[1]["held_by"] != D.holder_id() and rows[1]["waited_s"] >= 0.5


def test_lease_hold_of_a_lease_given_no_kind_is_not_journaled(tmp_path):
    path = tmp_path / "x.lock"
    with D.Lease(path):
        pass
    assert not (tmp_path / D.LOCK_JOURNAL_FILE).exists()


def test_the_lock_journal_is_beside_the_pass_lease(tmp_path):
    cfg = {"lease_file": ".seldon/dispatch.lock"}
    assert D.lock_journal_path(tmp_path, cfg) == tmp_path / ".seldon" / D.LOCK_JOURNAL_FILE


# ===================================================== one merge round in a scratch project (Part B step 3)

@pytest.mark.usefixtures("neo4j_available")
def test_lock_wait_and_lease_hold_of_one_merge_round_are_recorded_in_order(tmp_path, neo4j_driver, clean_test_db,
                                                                            monkeypatch):
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML, add_task, register, write_stub
    from tests import test_dispatch_parallel as TP

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    # As `test_dispatch_parallel`'s autouse fixture: the worktree round is under test here, not AD-037-R9's hold.
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    p = TP._project(tmp_path)
    add_task(p, "a", TP.NONEXCL.format(touches="out/a/"))
    write_stub(p, {"a": {"write": {"out/a/x.txt": "a\n"}}})
    ta = register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "a", "2026-10-07T00:00:01Z")
    TP._once(p)
    TP._wait_settled(p, neo4j_driver, ["a"])
    assert TP._finished(p, "a")[0]["outcome"] == "merged"

    # The locks' own rows: SEL-314's `step` rows, which share the journal, have their own test.
    rows = [r for r in _rows(D.lock_journal_path(p, {"lease_file": ".seldon/dispatch.lock"})) if r["event"] != "step"]
    by_request: dict = {}
    for r in rows:
        by_request.setdefault(r["request_id"], []).append(r)
    seen = set()
    for rid, rs in by_request.items():
        kinds = [r["event"] for r in rs]
        assert kinds == ["requested", "acquired", "released"], (rid, rs)
        assert _at(rs[0]) <= _at(rs[1]) <= _at(rs[2]), rs
        assert all(r["holder"] == rs[0]["holder"] and r["pid"] == rs[0]["pid"] for r in rs)
        seen.add(rs[0]["lock"])
    assert seen == {"pass_lease", "worktree_lease", "merge_lock"}, rows
    wt = [rs for rs in by_request.values() if rs[0]["lock"] == "worktree_lease"]
    assert len(wt) == 1 and wt[0][0]["task"] == ta
    merge = [rs for rs in by_request.values() if rs[0]["lock"] == "merge_lock"]
    # The merge lock is taken inside the worktree lease's hold: the supervisor merges before it releases its lease.
    assert any(_at(wt[0][1]) <= _at(m[1]) and _at(m[2]) <= _at(wt[0][2]) for m in merge), (wt, merge)
