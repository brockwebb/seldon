"""SEL-296: the next task launches when one finishes, not at the next five-minute tick.

`cc_tasks/2026-12-24_SEL-296_the_next_task_launches_when_one_finishes_not_at_the_next_five_minute_tick.md`.

The first part drives real passes on a scaffold project against a stand-in `launchctl` on PATH, whose job is a real
`dispatch once` in a new process, as launchd's is. No tick ever fires there, so a second launch can only come from the
first one's finish. The second part is the wait itself, on a job whose state the test sets.

No test reaches the machine's launchd: the scaffold's label is not a loaded job's, and `ask` leaves a job alone that runs in
another directory.
"""
from __future__ import annotations


import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub

LABEL = "com.test.sel296-dispatch"
#: Only a guard against a hang, never a measure: a wait ends as soon as what it waits for is there. At a load of 250
#: (2026-12-25) one real pass took four minutes, and 300 s here failed a test whose passes were all right.
WAIT_S = 1200

LAUNCHCTL = '''#!{python}
"""A stand-in `launchctl` for one job: `print` says what launchd says of it, `kickstart` runs a pass in a new process."""
import json, subprocess, sys, time
from pathlib import Path
state = Path({state!r})
calls = state / "calls.txt"
verb = sys.argv[1]
if verb == "print":
    runs = calls.read_text().count("kickstart") if calls.exists() else 0
    print("gui/0/{label} = {{\\n\\tstate = not running\\n\\tworking directory = {project}\\n\\truns = %d\\n}}" % runs)
elif verb == "kickstart":
    with calls.open("a") as fh:
        fh.write("kickstart\\n")
    if {only_count}:
        sys.exit(0)
    n = calls.read_text().count("kickstart")
    out = (state / ("pass_%d.log" % n)).open("w")
    subprocess.Popen([sys.executable, "-m", "seldon", "dispatch", "once"], cwd={project!r}, start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=out, stderr=out)
'''


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def project(tmp_path: Path, monkeypatch, only_count: bool = False, **dispatch) -> Path:
    """`only_count`: the stand-in launchd counts what it is asked and runs nothing."""
    p = make_project(tmp_path, dispatch_extra={"launchd_label": LABEL, **dispatch})
    state, path = tmp_path / "launchd", tmp_path / "path"
    state.mkdir()
    path.mkdir()
    exe = path / "launchctl"
    exe.write_text(LAUNCHCTL.format(python=sys.executable, state=str(state), label=LABEL, project=str(p),
                                    only_count=only_count),
                   encoding="utf-8")
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", f"{path}:{os.environ['PATH']}")
    return p


def two_tasks(p: Path, driver, dc, beside: bool = False) -> None:
    """`beside`: tasks that may run beside another, which a pass hands to a supervisor instead of running in place."""
    for n, stem in enumerate(("first", "second"), 1):
        add_task(p, stem, extra=f"**Exclusive:** no\n**Touches:** out/{stem}.txt\n" if beside else "")
        register(p, driver, dc, stem, f"2026-12-24T00:00:0{n}Z")


def kicks(p: Path) -> int:
    calls = p.parent / "launchd" / "calls.txt"
    return calls.read_text().count("kickstart") if calls.exists() else 0


def of(p: Path, kind: str) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def until(what: str, true, wait_s: float = WAIT_S):
    end = time.monotonic() + wait_s
    while time.monotonic() < end:
        got = true()
        if got:
            return got
        time.sleep(0.1)
    raise AssertionError(f"not within {wait_s} s: {what}")


def settled(p: Path, n: int) -> None:
    """The n-th pass launchd was asked for has ended: its lease is free and its outcome is written."""
    until(f"pass {n} asked for", lambda: kicks(p) >= n)
    log = p.parent / "launchd" / f"pass_{n}.log"
    until(f"pass {n} ended", lambda: "nothing eligible" in log.read_text() or "nothing evaluated" in log.read_text())


def asked_for_nothing(p: Path) -> None:
    """No process was started to ask: `request` starts it before the pass ends, and its log is made with it."""
    assert not (p / "logs" / "dispatch" / "next_pass.log").exists()
    assert kicks(p) == 0


# ============================================================================================== passes, for real

def test_the_second_task_launches_when_the_first_finishes(tmp_path, monkeypatch, neo4j_driver, dc):
    p = project(tmp_path, monkeypatch)
    two_tasks(p, neo4j_driver, dc)
    r = run_cli(p, dispatch_group, ["once"])
    assert r.exit_code == 0, r.output
    assert [f["source_file"] for f in of(p, D.EVENT_FINISHED)][:1] == ["cc_tasks/first.md"], r.output
    until("the second task finished with no tick", lambda: len(of(p, D.EVENT_FINISHED)) == 2)
    settled(p, 2)
    launched = of(p, D.EVENT_LAUNCHED)
    assert [x["source_file"] for x in launched] == ["cc_tasks/first.md", "cc_tasks/second.md"]
    assert launched[0]["claimed_by"] != launched[1]["claimed_by"], "one pass launched both"
    time.sleep(2)
    assert kicks(p) == 2, "the idle pass that followed the last finish asked for another"


def test_a_supervisors_finish_asks_for_the_next_pass_too(tmp_path, monkeypatch, neo4j_driver, dc):
    """The pass launches a detached supervisor and exits, so the finish is made with no pass, and no wrapper, running."""
    p = project(tmp_path, monkeypatch, only_count=True, max_parallel=2)
    two_tasks(p, neo4j_driver, dc, beside=True)
    r = run_cli(p, dispatch_group, ["once"])
    assert r.exit_code == 0 and "supervisor pid" in r.output, r.output
    assert "asked for" not in r.output, "the pass that only launched it asked"
    until("the supervisor's finish asked", lambda: kicks(p))
    assert [f["outcome"] for f in of(p, D.EVENT_FINISHED)] == ["merged"]


def test_the_next_pass_reads_the_stop_file_again(tmp_path, monkeypatch, neo4j_driver, dc):
    p = project(tmp_path, monkeypatch)
    two_tasks(p, neo4j_driver, dc)
    write_stub(p, {"first": {"primary_append": {".seldon/DISPATCH_STOP": "stop\n"}}})
    assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
    settled(p, 1)
    assert "stop_file" in (tmp_path / "launchd" / "pass_1.log").read_text()
    assert len(of(p, D.EVENT_LAUNCHED)) == 1


@pytest.mark.parametrize("spec, outcome", [
    ({"launch_error": "Error: no"}, "launch_failed"),
    ({"exit": 1}, "session_failed"),
])
def test_a_failed_launch_waits_for_the_tick(tmp_path, monkeypatch, neo4j_driver, dc, spec, outcome):
    p = project(tmp_path, monkeypatch)
    two_tasks(p, neo4j_driver, dc)
    write_stub(p, {"first": spec})
    run_cli(p, dispatch_group, ["once"])
    assert [f["outcome"] for f in of(p, D.EVENT_FINISHED)] == [outcome]
    asked_for_nothing(p)


def test_an_idle_a_stopped_and_a_dry_pass_wait_for_the_tick(tmp_path, monkeypatch, neo4j_driver, dc):
    p = project(tmp_path, monkeypatch)
    assert "nothing eligible" in run_cli(p, dispatch_group, ["once"]).output
    two_tasks(p, neo4j_driver, dc)
    run_cli(p, dispatch_group, ["once", "--dry-run"])
    (p / ".seldon" / "DISPATCH_STOP").write_text("stop\n", encoding="utf-8")
    assert "nothing evaluated" in run_cli(p, dispatch_group, ["once"]).output
    asked_for_nothing(p)


# ============================================================================================== which finishes count

def finish(outcome, child="s1", exit_code=0, result=True) -> dict:
    return {"event_type": D.EVENT_FINISHED, "payload": {"outcome": outcome, "child_session_id": child,
                                                        "exit_code": exit_code, "result_present": result}}


@pytest.mark.parametrize("outcome, counts", [
    ("merged", True), ("return_unfiled", True), ("parts_not_in_merge", True), ("merge_blocked", True),
    ("stop_gate_unpassed", True), ("launch_failed", False), ("session_failed", False), ("interrupted", False),
    ("usage_limit", False), ("database_unavailable", False), ("model_substituted", False), ("hard_stopped", False),
])
def test_which_outcomes_count(outcome, counts):
    from seldon.commands import dispatch_next_pass as NP
    e = finish(outcome)
    assert NP.took_a_task_off_the_queue(e["payload"], [e]) is counts


def test_a_kept_branch_blocked_a_second_time_does_not_count_and_its_landing_does():
    """A pass gates kept work again. Were a second block to count, a branch that stays red would start pass after pass."""
    from seldon.commands import dispatch_next_pass as NP
    first, again, landed = finish("merge_blocked"), finish("merge_blocked"), finish("merged")
    assert NP.took_a_task_off_the_queue(again["payload"], [first, again]) is False
    assert NP.took_a_task_off_the_queue(landed["payload"], [first, again, landed]) is True


# ============================================================================================== the wait

class Job:
    """launchd's one job: `states` are what `print` says, one a look, the last repeated."""

    def __init__(self, monkeypatch, *states):
        from seldon.commands import dispatch_next_pass as NP
        self.states, self.kicked, self.looks = list(states), 0, 0
        monkeypatch.setattr(NP, "launchctl", self)
        monkeypatch.setattr(NP, "POLL_S", 0.01)

    def __call__(self, verb, *args):
        if verb == "kickstart":
            self.kicked += 1
            return subprocess.CompletedProcess([], 0, "4242\n", "")
        s = self.states[min(self.looks, len(self.states) - 1)]
        self.looks += 1
        if s is None:
            return subprocess.CompletedProcess([], 113, "", "Could not find service")
        state, runs, cwd = s
        return subprocess.CompletedProcess(
            [], 0, f"gui/0/x = {{\n\tstate = {state}\n\tworking directory = {cwd}\n\truns = {runs}\n"
                   f"\tdomain = {{\n\t\tstate = active\n\t}}\n}}\n", "")


def test_it_waits_for_the_running_pass_to_end_and_asks_once(tmp_path, monkeypatch):
    from seldon.commands import dispatch_next_pass as NP
    here = str(tmp_path)
    job = Job(monkeypatch, ("running", 7, here), ("running", 7, here), ("not running", 7, here))
    assert "started" in NP.ask("x", tmp_path, wait_s=5)
    assert (job.looks, job.kicked) == (3, 1)


@pytest.mark.parametrize("states, said", [
    ([("running", 7), ("running", 8)], "already started"),          # the tick came first: that pass began after the finish
    ([("running", 7), ("not running", 8)], "already started"),
    ([("running", 7)], "still running"),                            # past one interval the tick is no later than this
    ([None], "not loaded"),
])
def test_it_leaves_the_job_alone(tmp_path, monkeypatch, states, said):
    from seldon.commands import dispatch_next_pass as NP
    job = Job(monkeypatch, *[s and (*s, str(tmp_path)) for s in states])
    assert said in NP.ask("x", tmp_path, wait_s=0.2)
    assert job.kicked == 0


def test_a_copy_of_a_repository_never_starts_the_real_ones_job(tmp_path, monkeypatch):
    """A clone carries the same `seldon.yaml`, so the same label."""
    from seldon.commands import dispatch_next_pass as NP
    job = Job(monkeypatch, ("not running", 7, "/somewhere/else"))
    assert "/somewhere/else" in NP.ask("x", tmp_path, wait_s=1)
    assert job.kicked == 0


def test_a_kickstart_that_fails_is_said(tmp_path, monkeypatch):
    from seldon.commands import dispatch_next_pass as NP
    job = Job(monkeypatch, ("not running", 7, str(tmp_path)))
    real = NP.launchctl
    monkeypatch.setattr(NP, "launchctl", lambda verb, *a: real(verb, *a) if verb == "print" else
                        subprocess.CompletedProcess([], 5, "", "Input/output error"))
    said = NP.ask("x", tmp_path, wait_s=1)
    assert "NOT started" in said and "Input/output error" in said and job.kicked == 0
