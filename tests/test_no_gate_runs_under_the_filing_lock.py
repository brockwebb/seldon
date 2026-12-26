"""SEL-276 (filing cee8e866, AD-034-R18): no gate, and no kept worktree's check, runs while a pass holds the filing lock.

On 2026-12-22 a pass in factory re-gated two kept branches for 25 minutes under the lock and two filings timed out.
SEL-273 moved R42's re-gate out. These are the other merges a pass makes itself: the breaker's re-merge, the regate (its
checks too), the landing of a dead supervisor's work, and that landing's re-try. Each is driven through `seldon dispatch
once`, serial and parallel. The gate command and the task's check each try to take the filing lock from their own
process and write down whether they could; the branch must still merge on a green gate and block on a red one.

The re-gate is forced the way it happens: main changed a file the branch also changed.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import filing as F
from seldon.core import redrive as RD
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

SHARED = "notes/shared.txt"
LINES = [f"line {i}\n" for i in range(30)]
PARTS = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n- `check: sh tools/check.sh`\n"
PARALLEL = {"max_parallel": 2, "gate_timeout_s": 60, "resources": {"neo4j": {"paths": []}}}
LANE = {"coordination_lane": {"name_pattern": "^OODA-", "slots": 1, "writes": ["notes/**", "out/**"],
                              "merge_wait_s": 60}}
MODES = {"serial": {}, "parallel": PARALLEL, "serial_lane": LANE}
#: A pid no process has.
DEAD_PID = 999_999
PROBE = """\
import fcntl, sys
lock, log, who = sys.argv[1:]
with open(lock, "a+") as fh:
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        said = "free"
    except BlockingIOError:
        said = "held"
with open(log, "a") as fh:
    fh.write(who + ":" + said + "\\n")
"""


class HolderDied(Exception):
    """Stands in for what killed the supervisor at its merge."""


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    from seldon.core import qc
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


def _payloads(p, kind, tid=None):
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind
            and (tid is None or (e.get("payload") or {}).get("task_id") == tid)]


def _state(driver, tid):
    with driver.session(database=NEO4J_DB) as s:
        return s.run("MATCH (t:ResearchTask {artifact_id: $i}) RETURN t.state AS s", i=tid).single()["s"]


def _once(p) -> str:
    res = run_cli(p, S.dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


class Case:
    """A project whose gate and whose task's check each say whether the filing lock was free while they ran."""

    def __init__(self, tmp_path, driver, dc, stem):
        self.driver, self.dc, self.stem = driver, dc, stem
        self.log = tmp_path / "lock.log"
        probe = tmp_path / "probe.py"
        probe.write_text(PROBE, encoding="utf-8")
        self.lock = F.lock_path((tmp_path / "proj").resolve(), None)
        say = f"{sys.executable} {probe} {self.lock} {self.log}"
        gate = (f"{say} gate; if grep -q RED {SHARED}; then echo 'FAILED tests/test_x.py::test_x - RED'; "
                f"echo '1 failed in 0.01s'; exit 1; fi; echo '1 passed in 0.01s'")
        self.p = p = make_project(tmp_path, dispatch_extra={"gate_command": gate})
        assert F.lock_path(p.resolve(), None) == self.lock, "the probe reads this project's own lock"
        self.write({SHARED: "".join(LINES), "tools/check.sh": f"{say} check\ntest ! -f blocked.txt\n"}, "the files")
        add_task(p, stem, PARTS)
        self.tid = register(p, driver, dc, stem, "2026-12-22T00:00:00Z")
        write_stub(p, {stem: {"write": {"out/work.txt": "work\n"}, "replace": {SHARED: ["line 0\n", "the branch\n"]},
                              "part_complete": ["A"], "stop_hook": True, "exit": 0}})

    def write(self, files: dict, message: str) -> None:
        for rel, text in files.items():
            (self.p / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.p / rel).write_text(text, encoding="utf-8")
            git(self.p, "add", rel)
        git(self.p, "commit", "-q", "-m", message, "--", *files)

    def main_changes_the_shared_file(self, red: bool) -> None:
        self.write({SHARED: "".join([*LINES[:-1], "RED\n" if red else "main\n"])}, "main changes the shared file")

    def mode(self, name: str) -> None:
        if MODES[name]:
            path = self.p / "seldon.yaml"
            conf = yaml.safe_load(path.read_text(encoding="utf-8"))
            conf["dispatch"].update(MODES[name])
            path.write_text(yaml.safe_dump(conf), encoding="utf-8")
            git(self.p, "commit", "-q", "-am", f"run as {name}")

    def finishes(self) -> list:
        return _payloads(self.p, D.EVENT_FINISHED, self.tid)

    def readings(self) -> list:
        return self.log.read_text(encoding="utf-8").split() if self.log.exists() else []


# ------------------------------------------------------------------ the kept branch each path answers, made for real

def _breaker(c: Case, monkeypatch, mode) -> None:
    """Blocked `classifier_breaker` with green work, the finish as it stood before DISP-002."""
    from tests.test_disp002_breaker import BREAKER
    spec = json.loads((c.p / "bin" / "stub_spec.json").read_text(encoding="utf-8"))
    spec[c.stem].update({"classifier_blocks": 3, "print": BREAKER})
    write_stub(c.p, spec)
    c.write({"seldon.yaml": _with(c.p, {"permission_mode": "auto"})}, "auto")
    with monkeypatch.context() as m:
        m.setattr(W, "is_green", lambda *a, **k: False)
        _once(c.p)
    assert c.finishes()[-1]["outcome"] == "classifier_breaker", c.finishes()[-1]


def _with(p: Path, extra: dict) -> str:
    conf = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    conf["dispatch"].update(extra)
    return yaml.safe_dump(conf)


def _unpassed(c: Case, monkeypatch, mode) -> None:
    """Blocked `stop_gate_unpassed`: the check fails while main holds `blocked.txt`, and main then drops it."""
    c.write({"blocked.txt": "x\n"}, "the check cannot pass yet")
    _once(c.p)
    assert c.finishes()[-1]["outcome"] == "stop_gate_unpassed", c.finishes()[-1]
    git(c.p, "rm", "-q", "blocked.txt")
    git(c.p, "commit", "-q", "-m", "the fix lands on main")
    # The regate's own checks are merge evidence, so its round gates only a session whose Stop gate deferred the full
    # tier to the round (SEL-132). This session is made one: a project with slices is the only other way to it.
    monkeypatch.setattr(W, "deferred_full_tier", lambda record: True)
    monkeypatch.setattr("seldon.core.completion_gate.deferred_full_tier", lambda record: True)   # SEL-328: its home


def _died(c: Case, monkeypatch, mode) -> None:
    """In progress, its session finished green, its holder gone at the merge."""
    def die(*a, **k):
        raise HolderDied()
    with monkeypatch.context() as m:
        m.setattr(W, "_merge", die)
        with pytest.raises(HolderDied):
            run_cli(c.p, S.dispatch_group, ["once"])
    assert _state(c.driver, c.tid) == "in_progress"
    holder = D.holder_id(DEAD_PID)
    with c.driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (t:ResearchTask {artifact_id: $i}) SET t.claimed_by = $c", i=c.tid, c=holder)
    if mode == "serial":
        return                      # an in-place claim: the pass lease is its proof (`reap_dead_inplace`)
    (named,) = _payloads(c.p, W.EVENT_WORKTREE_NAMED, c.tid)
    lease = D.worktree_lease_path(c.p, D.load_dispatch_config(c.p), c.stem)
    lease.parent.mkdir(parents=True, exist_ok=True)
    lease.write_text(json.dumps({"holder": holder, "pid": DEAD_PID, "task": c.tid, "worktree_task": c.tid,
                                 "stem": c.stem, "source_file": f"cc_tasks/{c.stem}.md", "worktree": None,
                                 "branch": None, "child_session_id": named["child_session_id"], "linked": [],
                                 "supervising": True}), encoding="utf-8")


def _died_and_waits(c: Case, monkeypatch, mode) -> None:
    """Blocked by an earlier release's pass with its landing left pending on the gate record."""
    _died(c, monkeypatch, "serial")
    (named,) = _payloads(c.p, W.EVENT_WORKTREE_NAMED, c.tid)
    append_event(c.p, make_event(D.EVENT_FINISHED, "dispatcher", "accepted", {
        "task_id": c.tid, "source_file": f"cc_tasks/{c.stem}.md", "child_session_id": named["child_session_id"],
        "exit_code": None, "result_present": False, "ok": False, "outcome": "holder_gone", "mode": "worktree",
        "worktree": named["worktree"], "branch": named["branch"],
        "landing": {"pending": "gate_record", "worktree": named["worktree"], "branch": named["branch"]}}))
    S.transition_task(project_dir=c.p, driver=c.driver, database=NEO4J_DB, domain_config=c.dc, artifact_id=c.tid,
                      current_state="in_progress", new_state="blocked", actor=S.ACTOR, authority="accepted",
                      session_id=None, block_reason="dispatcher: holder_gone")


PATHS = {"remerge": _breaker, "regate": _unpassed, "supervisor_lost": _died, "supervisor_lost_pending": _died_and_waits}
#: The lane mode only where the serial pass reaps through a line of its own.
CASES = [(path, mode) for path in PATHS for mode in ("serial", "parallel")] + [("supervisor_lost", "serial_lane")]


@pytest.mark.parametrize("red", [False, True], ids=["green", "red"])
@pytest.mark.parametrize("path,mode", CASES, ids=["-".join(x) for x in CASES])
@pytest.mark.usefixtures("neo4j_available")
def test_a_merge_the_pass_makes_runs_its_gate_and_checks_with_the_filing_lock_free(
        tmp_path, neo4j_driver, dc, monkeypatch, path, mode, red):
    c = Case(tmp_path, neo4j_driver, dc, "OODA-276" if mode == "serial_lane" else f"sel276_{path}")
    PATHS[path](c, monkeypatch, mode)
    c.main_changes_the_shared_file(red)
    c.mode(mode)
    before, n = len(c.readings()), len(c.finishes())
    out = _once(c.p)
    readings = c.readings()[before:]
    assert "gate:free" in readings or "gate:held" in readings, (readings, out)
    assert not [r for r in readings if r.endswith(":held")], readings
    if path == "regate":
        assert "check:free" in readings, readings
    (fin,) = c.finishes()[n:]
    if red:
        assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
        assert _state(neo4j_driver, c.tid) == "blocked"
        assert git(c.p, "show", "main:out/work.txt", check=False).returncode != 0
    else:
        assert fin["outcome"] == "merged" and fin["merge"]["gate"]["ok"] is True, (fin, out)
        assert _state(neo4j_driver, c.tid) == "completed"
        assert git(c.p, "show", "main:out/work.txt").stdout == "work\n"


def test_planted_control_the_probe_says_held_while_the_filing_lock_is_held(tmp_path):
    p = make_project(tmp_path)
    probe, log = tmp_path / "probe.py", tmp_path / "lock.log"
    probe.write_text(PROBE, encoding="utf-8")
    argv = [sys.executable, str(probe), str(F.lock_path(p, None)), str(log), "gate"]
    with F.filing_lock(p, None, holder="the test"):
        subprocess.run(argv, check=True)
    subprocess.run(argv, check=True)
    assert log.read_text().split() == ["gate:held", "gate:free"]


# ------------------------------------------------------------------ what the lock's order gave, kept without it

@pytest.mark.usefixtures("neo4j_available")
def test_a_dead_claim_whose_landing_waits_for_the_lock_does_not_hold_the_serial_queue(
        tmp_path, neo4j_driver, dc, monkeypatch):
    c = Case(tmp_path, neo4j_driver, dc, "sel276_queue")
    _died(c, monkeypatch, "serial")
    c.main_changes_the_shared_file(red=False)
    add_task(c.p, "sel276_next")
    nxt = register(c.p, neo4j_driver, dc, "sel276_next", "2026-12-22T00:01:00Z")
    write_stub(c.p, {"sel276_next": {"write": {"out/next.txt": "next\n"}}})
    out = _once(c.p)
    order = [(e["event_type"], e["payload"]["task_id"]) for e in read_events(c.p)
             if e["event_type"] in (D.EVENT_FINISHED, D.EVENT_LAUNCHED)][-3:]
    assert order == [(D.EVENT_FINISHED, c.tid), (D.EVENT_LAUNCHED, nxt), (D.EVENT_FINISHED, nxt)], out


@pytest.mark.usefixtures("neo4j_available")
def test_a_landing_that_fails_is_said_and_the_next_pass_lands_it(tmp_path, neo4j_driver, dc, monkeypatch):
    c = Case(tmp_path, neo4j_driver, dc, "sel276_again")
    _died(c, monkeypatch, "serial")

    def broken(*a, **k):
        raise RuntimeError("the merge round broke")
    with monkeypatch.context() as m:
        m.setattr(W, "_merge", broken)
        out = _once(c.p)
    assert "NOT done: RuntimeError: the merge round broke" in out, out
    assert _state(neo4j_driver, c.tid) == "in_progress" and c.finishes() == []
    _once(c.p)
    assert c.finishes()[-1]["outcome"] == "merged" and _state(neo4j_driver, c.tid) == "completed"


@pytest.mark.usefixtures("neo4j_available")
def test_a_kept_branch_the_pass_is_about_to_regate_is_not_redriven_first(tmp_path, neo4j_driver, dc, monkeypatch):
    """The automatic redrive runs under the lock, so before the regate now. A stop it answers itself on a kept branch
    whose checks would pass must still be merged, not run again from nothing; when the regate fails it is redriven."""
    c = Case(tmp_path, neo4j_driver, dc, "sel276_redrive")
    _unpassed(c, monkeypatch, "serial")
    append_event(c.p, make_event("huddle", "dispatcher", "accepted",
                                 {"task_id": c.tid, "reason": "check_unrunnable_wrong_tree"}))
    git(c.p, "commit", "-q", "-am", "the huddle")
    out = _once(c.p)
    assert c.finishes()[-1]["outcome"] == "merged", out
    assert _payloads(c.p, RD.EVENT_REDRIVE, c.tid) == []


@pytest.mark.usefixtures("neo4j_available")
def test_a_kept_branch_whose_regate_failed_is_redriven_by_the_next_pass(tmp_path, neo4j_driver, dc, monkeypatch):
    c = Case(tmp_path, neo4j_driver, dc, "sel276_redriven")
    _unpassed(c, monkeypatch, "serial")
    c.write({"blocked.txt": "x\n"}, "the check fails again")
    append_event(c.p, make_event("huddle", "dispatcher", "accepted",
                                 {"task_id": c.tid, "reason": "check_unrunnable_wrong_tree"}))
    git(c.p, "commit", "-q", "-am", "the huddle")
    _once(c.p)
    assert [r["outcome"] for r in _payloads(c.p, W.EVENT_REGATED, c.tid)] == ["fail"]
    _once(c.p)
    assert len(_payloads(c.p, RD.EVENT_REDRIVE, c.tid)) == 1
