"""SEL-098 Part B: under `optimistic` a kept branch holds what it wrote (AD-034-R46).

A kept branch (a task whose newest finish did not land, its branch still there, the task not ended) holds its measured
write set: the non-union paths it changed since its fork, measured by SEL-097's `edge_writes.measured_writes`
(SEL-098 ADDENDUM 01 section 2). Another task's merge round whose measured writes meet a held path waits, measured
again every `dispatch.kept_hold_poll_s`, for at most `dispatch.kept_hold_s`; then it proceeds, and the lapse is
recorded with the paths. The holding task's redrive goes first among launches. Under `declared` none of it runs.

Planted controls (AD-038-R45), each a real `seldon dispatch once` on the scaffold (the stub `claude`, real detached
supervisors, real git, zero model calls), with a real AD-034-R45 record (`tests/sel098_scaffold.py`):

* a merge meeting a held path waits, then proceeds and records the lapse after `kept_hold_s`;
* a merge with no common path, run beside it, is not held;
* a merge that waits proceeds as soon as the holder ends, with no lapse;
* the holder's redrive goes first among launches.

The wait itself and the measurement are also tried directly: the wait with a fake clock, the measurement on real git.
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import edge_writes as EW
from seldon.core import optimistic as OP
from seldon.core import qc
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, \
    write_stub
from tests.sel098_scaffold import opt_in, set_dispatch

PARALLEL = {"max_parallel": 3, "gate_command": "test ! -e RED", "merge_lock_timeout_s": 60, "gate_timeout_s": 60}
SETTLE_S = 120


# ════════════════════════════════════════════════════════════════════════ the wait, pure

class _Clock:
    def __init__(self):
        self.t = 0.0
        self.slept = []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


def _hold(measure, hold_s=10, poll_s=2, union=lambda paths: [p for p in paths if p.endswith(".jsonl")]):
    clock, records = _Clock(), []
    h = OP.KeptHold("m", hold_s, poll_s, measure, union, lambda kind, payload: records.append((kind, payload)),
                    clock=clock, sleep=clock.sleep)
    return h, clock, records


def test_a_merge_meeting_a_held_path_waits_until_the_hold_is_gone():
    held = iter([{"k": ["shared.txt", "k.txt"]}, {"k": ["shared.txt", "k.txt"]}, {}])
    h, clock, records = _hold(lambda: next(held))
    h.wait(["shared.txt", "m.txt"])
    assert clock.slept == [2, 2], "re-measured every poll"
    assert records == [(OP.EVENT_KEPT_HOLD_WAITED, {"task_id": "m", "holder": "k", "paths": ["shared.txt"],
                                                    "kept_hold_s": 10})], "one record per holder and paths"
    assert h.record() == {"waited_s": 4, "lapsed": False, "holders": {"k": ["shared.txt"]}, "kept_hold_s": 10}


def test_a_merge_proceeds_after_kept_hold_s_and_records_the_lapse_with_the_paths():
    h, clock, records = _hold(lambda: {"k": ["shared.txt"]}, hold_s=5, poll_s=2)
    h.wait(["shared.txt"])
    assert clock.slept == [2, 2, 1], "never past kept_hold_s"
    assert [k for k, _ in records] == [OP.EVENT_KEPT_HOLD_WAITED, OP.EVENT_KEPT_HOLD_LAPSED]
    lapse = records[-1][1]
    assert lapse["paths"] == ["shared.txt"] and lapse["holders"] == {"k": ["shared.txt"]} and lapse["waited_s"] == 5
    h.wait(["shared.txt"])
    assert clock.slept == [2, 2, 1] and len(records) == 2, "the bound is the merge's: a later round does not wait"
    assert h.record()["lapsed"] is True


def test_a_merge_with_no_common_path_or_only_a_union_ledger_in_common_is_not_held():
    h, clock, records = _hold(lambda: {"k": ["k.txt"]})
    h.wait(["m.txt", "ledger.jsonl"])
    assert clock.slept == [] and records == [] and h.record() is None
    assert OP.meets(["ledger.jsonl"], {"k": ["ledger.jsonl"]}, lambda ps: [p for p in ps if p.endswith(".jsonl")]) \
        == {}


# ════════════════════════════════════════════════════════════════════════ the measurement, real git

def _git(p: Path, *a) -> str:
    return subprocess.run(["git", *a], cwd=p, check=True, capture_output=True, text=True).stdout.strip()


def _kept_repo(tmp_path):
    p = tmp_path / "repo"
    p.mkdir()
    _git(p, "init", "-q", "-b", "main")
    _git(p, "config", "user.email", "t@t")
    _git(p, "config", "user.name", "t")
    (p / ".gitattributes").write_text("ledger.jsonl merge=union\n")
    (p / "shared.txt").write_text("base\n")
    _git(p, "add", "-A")
    _git(p, "commit", "-q", "-m", "base")
    base = _git(p, "rev-parse", "HEAD")
    _git(p, "checkout", "-q", "-b", "worktree-k")
    (p / "shared.txt").write_text("k\n")
    (p / "ledger.jsonl").write_text('{"event_id": "1"}\n')
    _git(p, "add", "-A")
    _git(p, "commit", "-q", "-m", "k")
    _git(p, "checkout", "-q", "main")
    fin = {"event_type": "dispatch_finished",
           "payload": {"task_id": "k", "outcome": "merge_blocked", "branch": "worktree-k", "base": base}}
    return p, fin


def _union(p):
    from seldon.core import worktree as WT
    return lambda paths: WT.union_files(p, paths)


def test_a_kept_branch_holds_its_non_union_paths_measured_as_the_edge_audit_measures_them(tmp_path):
    p, fin = _kept_repo(tmp_path)
    assert EW.measured_writes(p, "main", [fin], "k")["source"] == EW.SOURCE_KEPT_BRANCH
    assert OP.held_paths(p, "main", [fin], _union(p), lambda _t: "blocked") == {"k": ["shared.txt"]}
    assert OP.held_paths(p, "main", [fin], _union(p), lambda _t: "blocked", exclude="k") == {}, "never itself"
    assert OP.redrive_first(p, "main", [fin], _union(p)) == {"k"}


def test_a_kept_redrive_goes_ahead_of_older_work_into_the_plan_under_both_modes(tmp_path):
    """SEL-193 (AD-041-R1, R5; plan item 4): the rule half of `test_the_holders_redrive_goes_first_among_launches`,
    on a real kept branch. `z` is older than `k`, so FIFO alone puts it first. Under `optimistic` the kept branch that
    holds `shared.txt` makes `k`'s redrive first (`redrive_first`) and both undeclared tasks launch, `k` first. Under
    `declared` the kept branch is finished work waiting to land (`finished_first`, SEL-142), so `k` goes first, and
    both being exclusive only `k` launches."""
    p, fin = _kept_repo(tmp_path)
    rows = [{"task_id": "z", "created_at": "2026-12-02T00:00:01Z"},
            {"task_id": "k", "created_at": "2026-12-02T00:00:02Z"}]
    assert [r["task_id"] for r in D.fifo(rows, first=())] == ["z", "k"]

    def plan(first, optimistic):
        order = [r["task_id"] for r in D.fifo(rows, first=first)]
        undeclared = D.parse_concurrency(None, None, {}, optimistic=optimistic)
        return D.plan_launches([{"task_id": t, "concurrency": undeclared} for t in order], [], 3, {})

    first = OP.redrive_first(p, "main", [fin], _union(p))
    assert first == {"k"}
    assert plan(first, optimistic=True) == {"launch": ["k", "z"], "deferred": {}}

    def branch_exists(b):
        return subprocess.run(["git", "rev-parse", "--verify", "-q", f"refs/heads/{b}"], cwd=p,
                              capture_output=True).returncode == 0
    first = D.finished_first([fin], set(), branch_exists)
    assert first == {"k"}
    assert plan(first, optimistic=False) == {"launch": ["k"], "deferred": {
        "z": {"reason": "exclusive_waits", "with": ["k"], "overlap": []}}}


@pytest.mark.parametrize("state", OP.ENDED_STATES)
def test_an_ended_holder_holds_nothing(tmp_path, state):
    p, fin = _kept_repo(tmp_path)
    assert OP.held_paths(p, "main", [fin], _union(p), lambda _t: state) == {}


def test_a_holder_that_landed_or_whose_branch_is_gone_holds_nothing(tmp_path):
    p, fin = _kept_repo(tmp_path)
    landed = {"event_type": "dispatch_finished",
              "payload": {"task_id": "k", "outcome": "merged", "branch": "worktree-k2", "merge": {"commit": "x"}}}
    assert OP.held_paths(p, "main", [fin, landed], _union(p), lambda _t: "completed") == {}
    _git(p, "branch", "-D", "worktree-k")
    assert OP.held_paths(p, "main", [fin], _union(p), lambda _t: "blocked") == {}


# ════════════════════════════════════════════════════════════════════════ planted controls, real passes

pytestmark_db = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _parallel_opted_in(monkeypatch):
    """AD-037-R9's hold is not under test here (R46 is): this stands in for an R9 opt-in naming the scaffold, as
    `tests/test_dispatch_parallel.py` does. R45's record is real (`opt_in`), since each supervisor loads it."""
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _once(p, *argv):
    res = run_cli(p, dispatch_group, ["once", *argv])
    assert res.exit_code == 0, res.output
    return res.output


def _wait_settled(p, driver, names):
    deadline = time.monotonic() + SETTLE_S
    while time.monotonic() < deadline:
        states = task_states(driver)
        leases = D.worktree_leases(p, {"lease_dir": ".seldon/leases"})
        if all(states.get(n) not in ("in_progress", None) for n in names) and not any(x["held"] for x in leases):
            return
        time.sleep(0.25)
    logs = {n: (p / "logs" / "dispatch" / f"{n}.supervisor.log") for n in names}
    raise AssertionError(f"not settled after {SETTLE_S} s: {task_states(driver)}\n"
                         + "\n".join(f"--- {n}\n{f.read_text() if f.exists() else '(none)'}" for n, f in logs.items()))


def _finish(p, task_id):
    return [e["payload"] for e in read_events(p)
            if e["event_type"] == D.EVENT_FINISHED and e["payload"].get("task_id") == task_id][-1]


def _holds(p, kind):
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _kept_holder(tmp_path, neo4j_driver, dc, **dispatch):
    """`k` runs alone, writes `shared.txt` and `RED`, and its merge gate (`test ! -e RED`) blocks it `regate_red`:
    a kept branch with its worktree kept for a redrive, under `optimistic`."""
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    opt_in(p)
    set_dispatch(p, concurrency="optimistic", **dispatch)
    for stem in ("k", "m", "n", "z"):
        add_task(p, stem)
    write_stub(p, {"k": {"write": {"shared.txt": "k\n", "RED": "red\n"}},
                   "m": {"write": {"shared.txt": "m\n", "out/m.txt": "m\n"}},
                   "n": {"write": {"out/n.txt": "n\n"}},
                   "z": {"write": {"out/z.txt": "z\n"}}})
    tk = register(p, neo4j_driver, dc, "k", "2026-12-02T00:00:02Z")
    out = _once(p)
    assert f"launching {tk[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["k"])
    fin = _finish(p, tk)
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    assert task_states(neo4j_driver)["k"] == "blocked"
    return p, tk


@pytestmark_db
def test_a_merge_meeting_a_held_path_waits_then_proceeds_and_records_the_lapse(tmp_path, neo4j_driver,
                                                                              clean_test_db, dc):
    """Planted: `m` writes `shared.txt`, which kept `k` holds; `n`, launched beside it, writes only its own path.
    `m`'s merge waits `kept_hold_s`, then merges with the lapse on record; `n` merges with no hold."""
    hold_s = 3
    p, tk = _kept_holder(tmp_path, neo4j_driver, dc, kept_hold_s=hold_s, kept_hold_poll_s=0.25)
    tm = register(p, neo4j_driver, dc, "m", "2026-12-02T00:00:03Z")
    tn = register(p, neo4j_driver, dc, "n", "2026-12-02T00:00:04Z")
    out = _once(p)
    assert f"launching {tm[:8]}" in out and f"launching {tn[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["m", "n"])
    assert task_states(neo4j_driver)["m"] == "completed" and task_states(neo4j_driver)["n"] == "completed"

    waited = _holds(p, OP.EVENT_KEPT_HOLD_WAITED)
    assert waited == [{"task_id": tm, "holder": tk, "paths": ["shared.txt"], "kept_hold_s": hold_s}], waited
    (lapsed,) = _holds(p, OP.EVENT_KEPT_HOLD_LAPSED)
    assert lapsed["task_id"] == tm and lapsed["paths"] == ["shared.txt"] and lapsed["holders"] == {tk: ["shared.txt"]}
    assert lapsed["waited_s"] >= hold_s
    rec = _finish(p, tm)["merge"][OP.MERGE_KEY]
    assert rec["lapsed"] is True and rec["holders"] == {tk: ["shared.txt"]} and rec["waited_s"] >= hold_s
    assert OP.MERGE_KEY not in _finish(p, tn)["merge"], "a merge with no common path is not held"
    assert all(h["task_id"] != tn for h in waited)


@pytestmark_db
def test_a_waiting_merge_proceeds_as_soon_as_the_holder_ends(tmp_path, neo4j_driver, clean_test_db, dc):
    """Planted: the same meet with a long `kept_hold_s`. The test ends `k` (withdrawn) once `m`'s wait is on record;
    `m` merges well inside `kept_hold_s`, with no lapse: the wait is measured, not slept."""
    hold_s = 120
    p, tk = _kept_holder(tmp_path, neo4j_driver, dc, kept_hold_s=hold_s, kept_hold_poll_s=0.25)
    tm = register(p, neo4j_driver, dc, "m", "2026-12-02T00:00:03Z")
    _once(p)
    deadline = time.monotonic() + SETTLE_S
    while not _holds(p, OP.EVENT_KEPT_HOLD_WAITED) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert _holds(p, OP.EVENT_KEPT_HOLD_WAITED), "m's merge never met k's held path"
    S.transition_task(project_dir=p, driver=neo4j_driver, database=NEO4J_DB, domain_config=dc, artifact_id=tk,
                      current_state="blocked", new_state="withdrawn", actor="human", authority="accepted",
                      terminal_reason="SEL-098 control: the holder is ended while a merge waits on it",
                      session_id=None)
    _wait_settled(p, neo4j_driver, ["m"])
    assert task_states(neo4j_driver)["m"] == "completed"
    assert _holds(p, OP.EVENT_KEPT_HOLD_LAPSED) == []
    rec = _finish(p, tm)["merge"][OP.MERGE_KEY]
    assert rec["lapsed"] is False and rec["waited_s"] < hold_s / 2, rec


@pytestmark_db
def test_the_holders_redrive_goes_first_among_launches(tmp_path, neo4j_driver, clean_test_db, dc):
    """Planted: `z` was created before `k`, so FIFO puts it first. Once `k` is redriven its kept branch still holds
    `shared.txt`, and under `optimistic` it goes first. Under `declared` it goes first too since SEL-142 (AD-034
    ADDENDUM 30: a redrive whose kept branch exists is finished work waiting to land); both tasks, undeclared, are
    exclusive there, so only `k` would launch. Before SEL-142 `declared` was FIFO here and launched `z`.

    SEL-193 (AD-041-R5): kept whole-pass for its wiring claim: the pass's queue (`evaluate_queue`) hands
    `_redrive_first`'s reading of a real kept branch, made by a real pass, to `fifo`, under each mode, and the
    `--dry-run` plan follows it. No other whole-pass test fails when that hand-off is dropped (`first=()`; SEL-193
    break WB3, 11 files). The rule claim is
    `test_a_kept_redrive_goes_ahead_of_older_work_into_the_plan_under_both_modes`."""
    p, tk = _kept_holder(tmp_path, neo4j_driver, dc)
    tz = register(p, neo4j_driver, dc, "z", "2026-12-02T00:00:01Z")
    res = run_cli(p, dispatch_group, ["redrive", tk])
    assert res.exit_code == 0, res.output
    assert _dry_run(p)["would_launch"] == [tk, tz]
    set_dispatch(p, concurrency="declared")
    assert _dry_run(p)["would_launch"] == [tk]


def _dry_run(p) -> dict:
    """The parallel pass's `--dry-run` plan: the JSON object it prints last."""
    lines = _once(p, "--dry-run").splitlines()
    start = max(i for i, line in enumerate(lines) if line == "{")
    return json.loads("\n".join(lines[start:]))
