"""SEL-314: a pass and a finish record how long each of their steps took, on the dispatcher's lock journal.

On 2026-12-25 factory's launching passes held the lease for a median of 199 s before they claimed a task, and no record
said which step took it (`docs/evidence/diag014/segments_per_day.txt`). What is held here is the sensor: which step is the
largest, that the rows add up to the hold, and that they are there when a pass launches nothing, fails or is killed.

Each scenario is a real pass over a scratch project. Its clock is a stand-in (SEL-154): it moves one second for each
command started and each graph query, and by what a stand-in step adds, so no reading depends on the machine's load. The
supervisor is another process and keeps the real clock; only the sum is asserted of it.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_stations as ST
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import step_times as STEPS
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, write_stub

#: A guard against a hang, not a window (SEL-296).
HANG_S = 600


class Clock:
    """Seconds that pass only when something is done: a command, a graph query, or `add`."""

    def __init__(self):
        self.now = 1000.0
        self.unnamed: list = []             # what ran in a pass under no step's name

    def ran(self, what) -> None:
        self.now += 1
        if STEPS._open and len(STEPS._open[-1].stack) == 1:
            self.unnamed.append(str(what)[:200])

    def __call__(self) -> float:
        return self.now

    def add(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch):
    import neo4j
    c = Clock()
    monkeypatch.setattr(STEPS, "clock", c)

    class Popen(subprocess.Popen):
        def __init__(self, *a, **k):
            c.ran(a[0] if a else k.get("args"))
            super().__init__(*a, **k)
    monkeypatch.setattr(subprocess, "Popen", Popen)
    for cls in (neo4j.Session, neo4j.ManagedTransaction, neo4j.Transaction):
        real = cls.run

        def run(self, *a, _real=real, **k):
            c.ran(a[0] if a else k.get("query"))
            return _real(self, *a, **k)
        monkeypatch.setattr(cls, "run", run)
    return c


@pytest.fixture(autouse=True)
def _alone(monkeypatch, tmp_path):
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setenv(D.SCRATCH_HOME_ENV, str(tmp_path / "scratch_home"))


def _slow(monkeypatch, clock, module, name: str, seconds: float) -> None:
    real = getattr(module, name)

    def slow(*a, **k):
        clock.add(seconds)
        return real(*a, **k)
    monkeypatch.setattr(module, name, slow)


def _rows(p: Path) -> list:
    path = p / ".seldon" / D.LOCK_JOURNAL_FILE
    return [json.loads(line) for line in path.read_text().splitlines()]


def _hold(p: Path, lock: str) -> tuple:
    """The one hold of `lock`: its step rows up to its release, its `held_s` (None if never released), the step rows
    after it."""
    [request] = {r["request_id"] for r in _rows(p) if r["lock"] == lock}
    rows = [r for r in _rows(p) if r["request_id"] == request]
    at = next((i for i, r in enumerate(rows) if r["event"] == "released"), None)
    before, after = (rows, []) if at is None else (rows[:at], rows[at:])
    steps = [[r for r in part if r["event"] == "step"] for part in (before, after)]
    return steps[0], rows[at]["held_s"] if at is not None else None, steps[1]


def _by_step(rows: list) -> dict:
    out: dict = {}
    for r in rows:
        out[r["step"]] = out.get(r["step"], 0) + r["seconds"]
    return out


def _adds_up(rows: list, held_s: float) -> None:
    assert abs(sum(r["seconds"] for r in rows) - held_s) <= max(0.05 * held_s, 1.0), (held_s, _by_step(rows))


def _one_task(tmp_path, driver, stem="a", **extra) -> tuple:
    p = make_project(tmp_path, dispatch_extra=extra)
    add_task(p, stem, "**Exclusive:** no\n**Touches:** out/\n")
    write_stub(p, {stem: {"write": {f"out/{stem}.txt": "x\n"}}})
    return p, register(p, driver, load_domain_config(RESEARCH_YAML), stem, "2026-12-25T00:00:01Z")


def _once(p: Path) -> str:
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _running(pid: int) -> bool:
    """Is this process's child still running? Reaped here, or already by `subprocess`, which leaves none to wait for."""
    try:
        return os.waitpid(pid, os.WNOHANG)[0] == 0
    except ChildProcessError:
        return False


def test_the_slowest_step_is_the_largest_and_the_steps_add_up_to_the_hold(
        tmp_path, neo4j_driver, clean_test_db, clock, monkeypatch):
    """One serial pass, whose hold covers the launch, the session and the finish."""
    p, ta = _one_task(tmp_path, neo4j_driver)
    _slow(monkeypatch, clock, ST, "premise_review", 600)
    _slow(monkeypatch, clock, S, "_launch_cmd", 400)
    _slow(monkeypatch, clock, W, "_file_return_at_merge", 300)
    _once(p)
    assert task_states(neo4j_driver)["a"] == "completed"
    rows, held_s, after = _hold(p, D.LOCK_PASS_LEASE)
    _adds_up(rows, held_s)
    assert not after
    names = [r["step"] for r in rows]
    to_claim = _by_step(rows[:names.index("claim") + 1])
    assert max(to_claim, key=to_claim.get) == "premise_review" and to_claim["premise_review"] >= 600, to_claim
    assert {r["task"] for r in rows if r["step"] == "premise_review"} == {ta}
    # The launch's own step, the session and each of the finish's steps have their names.
    got = _by_step(rows)
    assert got["launch"] >= 400 and got["return"] >= 300, got
    assert {"tree_state", "evaluate_queue", "reconcile", "claim", "session", "gate", "completion", "fast_forward",
            "record", "push", "sweep"} <= set(got), got
    assert not clock.unnamed, "a command or a graph query of the pass runs under no step's name"


def test_a_pass_that_launches_nothing_records_its_steps(tmp_path, neo4j_driver, clean_test_db, clock, monkeypatch):
    p = make_project(tmp_path, dispatch_extra={"max_parallel": 2})
    _slow(monkeypatch, clock, S, "_unreconciled", 0)
    _slow(monkeypatch, clock, D, "union_state", 90)
    assert "nothing launched" in _once(p)
    rows, held_s, _after = _hold(p, D.LOCK_PASS_LEASE)
    _adds_up(rows, held_s)
    got = _by_step(rows)
    assert max(got, key=got.get) == "evaluate_queue" and "claim" not in got, got
    assert not clock.unnamed, "a command or a graph query of the pass runs under no step's name"


def test_a_pass_that_dies_in_a_step_leaves_the_steps_it_finished_and_the_one_it_died_in(
        tmp_path, neo4j_driver, clean_test_db, clock, monkeypatch):
    p, _ta = _one_task(tmp_path, neo4j_driver)

    def dies(*a, **k):
        clock.add(50)
        raise KeyboardInterrupt
    monkeypatch.setattr(D, "union_state", dies)
    try:
        run_cli(p, dispatch_group, ["once"])
    except KeyboardInterrupt:
        pass
    rows, held_s, _after = _hold(p, D.LOCK_PASS_LEASE)
    _adds_up(rows, held_s)
    [died] = [r for r in rows if r.get("raised")]
    assert died["step"] == "evaluate_queue" and died["raised"] == "KeyboardInterrupt" and died["seconds"] >= 50
    assert {"reconcile", "tree_state"} <= {r["step"] for r in rows[:rows.index(died)]}


def test_a_killed_holder_leaves_the_steps_it_finished(tmp_path):
    lock = tmp_path / ".seldon" / "dispatch.lock"
    code = (f"import sys, pathlib\nsys.path.insert(0, {str(Path(D.__file__).parents[2])!r})\n"
            "from seldon.core import dispatch as D, step_times as STEPS\n"
            "now = [0.0]\nSTEPS.clock = lambda: now[0]\n"
            f"lease = D.Lease(pathlib.Path({str(lock)!r}), kind=D.LOCK_PASS_LEASE).__enter__()\n"
            "STEPS.open_recording(lease.step, 'pass')\n"
            "with STEPS.step('reconcile'):\n    now[0] += 7\n"
            "with STEPS.step('push'):\n    now[0] += 9\n    print('in push', flush=True)\n    sys.stdin.read()\n")
    child = subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert child.stdout.readline().strip() == "in push"
    finally:
        os.kill(child.pid, signal.SIGKILL)
        child.communicate()
    rows, held_s, _after = _hold(tmp_path, D.LOCK_PASS_LEASE)
    assert [(r["step"], r["seconds"]) for r in rows] == [("reconcile", 7.0)] and held_s is None


def test_a_supervisor_records_its_finish_and_its_removals_after_its_release(tmp_path, neo4j_driver, clean_test_db):
    """The real supervisor, on the real clock, over the tracked store: its first journal commit moves main, so the
    round rebases."""
    p, _ta = _one_task(tmp_path, neo4j_driver, max_parallel=2, merge_lock_timeout_s=HANG_S, gate_timeout_s=HANG_S)
    pid = int(re.search(r"supervisor pid (\d+)", _once(p)).group(1))
    log = p / "logs/dispatch/a.supervisor.log"
    deadline = time.monotonic() + HANG_S
    while _running(pid):
        assert time.monotonic() < deadline, log.read_text() if log.exists() else "no supervisor log"
        time.sleep(0.2)
    assert task_states(neo4j_driver)["a"] == "completed"
    rows, held_s, after = _hold(p, D.LOCK_WORKTREE_LEASE)
    _adds_up(rows, held_s)
    got = _by_step(rows)
    assert {"session", "gate", "rebase", "merge_lock_wait", "fast_forward", "completion", "record", "push"} <= set(got), got
    assert "sweep" not in got and {"sweep", "removals"} <= set(_by_step(after)), (got, after)


# ================================================================================= the module's own rules

@pytest.fixture
def recorded(monkeypatch):
    c, rows = Clock(), []
    monkeypatch.setattr(STEPS, "clock", c)
    rec = STEPS.open_recording(lambda name, seconds, **f: rows.append((name, seconds, f)), "root")
    yield c, rows, rec
    STEPS.close_recording(rec)


def test_a_step_counts_its_own_time_and_a_whole_step_all_of_it(recorded):
    c, rows, rec = recorded
    with STEPS.step("launch"):
        c.add(2)
        with STEPS.step("push"):
            c.add(5)
        c.add(1)
    with STEPS.step("session", whole=True):
        c.add(10)
        with STEPS.step("push"):
            c.add(5)
    c.add(4)
    STEPS.close_recording(rec)
    assert rows == [("push", 5, {}), ("launch", 3, {}), ("session", 15, {}), ("root", 4, {})]


def test_a_step_with_no_recording_or_in_another_thread_writes_nothing(recorded):
    c, rows, rec = recorded

    def work():
        with STEPS.step("reader"):
            c.add(3)
    t = threading.Thread(target=work)
    t.start()
    t.join()
    STEPS.close_recording(rec)
    with STEPS.step("later"):
        c.add(3)
    assert rows == [("root", 3, {})]


def test_a_journal_that_cannot_be_written_fails_no_step(tmp_path, capsys):
    (tmp_path / "file").write_text("")
    lease = D.Lease(tmp_path / "x.lock", kind=D.LOCK_PASS_LEASE, journal=tmp_path / "file" / "journal.jsonl")
    lease.step("push", 1.0)
    assert "was not written" in capsys.readouterr().err
