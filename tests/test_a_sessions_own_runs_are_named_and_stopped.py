"""SEL-364 (factory's filing 793d0976): a session's end names the runs it leaves, and a stop reaches every one of them.

SEL-362 counted 5 of 2,169 sessions that ended with a run of theirs still going; nobody was told, and two of those runs
were done again. The dispatcher knew a session only by its process group, and every run a session starts has a group of
its own (`docs/evidence/owned_stop/README.md`).

Every process here is real, is started by this file, writes its own pid, and is stopped by that pid at the end of its
test. A process is a Python here unless a test says otherwise, because macOS hides the environment of its own programs.
No Neo4j.
"""
from __future__ import annotations

import json
import os
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
from click.testing import CliRunner

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import controls as CT
from seldon.core import dispatch as D
from seldon.core import interruption as INT
from seldon.core.events import read_events
from tests.dispatch_scaffold import make_project

PY = shlex.quote(sys.executable)
#: Longer than any test; the fixture stops whatever is left.
LIVES_S = 90

#: A process that writes its pid to argv[1] and lives.
RUN = f"import os, sys, time; open(sys.argv[1], 'w').write(str(os.getpid())); time.sleep({LIVES_S})"
#: The same, ignoring SIGTERM.
DEAF = "import signal; signal.signal(signal.SIGTERM, signal.SIG_IGN); " + RUN
#: A process that starts RUN as its child, then does what RUN does.
PARENT = f"import subprocess, sys; subprocess.Popen([sys.executable, '-c', {RUN!r}, sys.argv[2]]); " + RUN
#: A stand-in session: starts tree_test.py's four children, waits until all have written their pids, then does as
#: argv[2] says: `stay`, or exits with that code.
SESSION = f"""
import os, subprocess, sys, time
d, then = sys.argv[1], sys.argv[2]
at = lambda n: os.path.join(d, n)
subprocess.Popen([sys.executable, "-c", {PARENT!r}, at("plain"), at("grandchild")])
subprocess.Popen([sys.executable, "-c", {RUN!r}, at("own_group")], preexec_fn=os.setpgrp)
subprocess.Popen(["/bin/sh", "-c", {CT.START_LINE!r} + ' "$@" & exit 0', "sh", sys.executable, "-c", {RUN!r}, at("setsid")]).wait()
while not all(os.path.exists(at(n)) and open(at(n)).read() for n in ("plain", "grandchild", "own_group", "setsid")):
    time.sleep(0.02)
open(at("ready"), "w").write("1")
if then == "stay":
    time.sleep({LIVES_S})
sys.exit(int(then))
"""
CHILDREN = ("plain", "grandchild", "own_group", "setsid")


def _alive(pid: int) -> bool:
    s = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(s) and not s.startswith("Z")


def _wait(test, what: str, timeout: float = 20.0) -> None:
    end = time.monotonic() + timeout
    while not test():
        assert time.monotonic() < end, f"waited {timeout:g} s for {what}"
        time.sleep(0.02)


def _written(path: Path) -> bool:
    return path.exists() and bool(path.read_text())


class Runs:
    """The folder this test's processes write their pids to, and the processes it started itself."""

    def __init__(self, folder: Path):
        self.folder, self.started = folder, []
        folder.mkdir()

    def pid(self, name: str) -> int:
        _wait(lambda: _written(self.folder / name), f"{name}'s pid")
        return int((self.folder / name).read_text())

    def start(self, name: str, session: str | None, code: str = RUN, *more, **kw) -> int:
        env = {k: v for k, v in os.environ.items() if k != "SELDON_SESSION_ID"}
        env.update({"SELDON_SESSION_ID": session} if session else {})
        self.started.append(subprocess.Popen([sys.executable, "-c", code, str(self.folder / name), *more], env=env,
                                             start_new_session=True, **kw))
        return self.pid(name)

    def living(self) -> list:
        return sorted(p.name for p in self.folder.iterdir()
                      if p.name != "ready" and _written(p) and _alive(int(p.read_text())))

    def end(self) -> None:
        for p in self.folder.iterdir():
            if p.name != "ready" and _written(p) and _alive(int(p.read_text())):
                os.kill(int(p.read_text()), signal.SIGKILL)
        for proc in self.started:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
        _wait(lambda: not self.living(), "this test's own processes to end")


@pytest.fixture
def runs(tmp_path):
    r = Runs(tmp_path / "runs")
    yield r
    r.end()


@pytest.fixture
def child(request):
    """A session id no other process has."""
    return f"sel364-{os.getpid()}-{abs(hash(request.node.name))}"


def _session(p: Path, runs: Runs, child: str, then: str, **kw) -> int:
    kw.setdefault("inspector", lambda: {})
    return S._run([sys.executable, "-c", SESSION, str(runs.folder), then], p, p / "s.log", child,
                  inspect_every_s=0.2, **kw)


def _finish(p: Path, child: str) -> dict:
    S._emit(p, None, D.EVENT_FINISHED, {"task_id": "t", "child_session_id": child, "ok": False})
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED][-1]


# =============================================================================== Part A: a session that ends is read

@pytest.mark.parametrize("code", ["0", "1"], ids=["by itself, or told to stop", "by a usage limit"])
def test_runs_left_by_a_session_that_ended_are_named_and_not_stopped(tmp_path, runs, child, capsys, code):
    p = make_project(tmp_path)
    assert _session(p, runs, child, code) == int(code)
    assert runs.living() == sorted(CHILDREN), "a run was stopped because its session ended"
    fin = _finish(p, child)
    assert {r["pid"] for r in fin["left_running"]} == {runs.pid(n) for n in CHILDREN}, fin["left_running"]
    said = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("left running:")]
    assert len(said) == 1 and all(str(runs.pid(n)) in said[0] for n in CHILDREN), said


def test_a_named_run_carries_no_command_line_and_no_environment(tmp_path, runs, child, monkeypatch):
    monkeypatch.setenv("SEL364_NOTE", "in-the-environment")
    p = make_project(tmp_path)
    _session(p, runs, child, "0")
    rows = _finish(p, child)["left_running"]
    assert rows and all(set(r) == {"pid", "started", "name"} for r in rows), rows
    assert all(r["started"].endswith("Z") for r in rows), rows
    text = json.dumps(rows)
    assert "in-the-environment" not in text and "import" not in text and str(runs.folder) not in text, rows


def test_an_end_with_nothing_left_is_named_as_an_empty_list(tmp_path, child):
    p = make_project(tmp_path)
    assert S._run([sys.executable, "-c", "pass"], p, p / "s.log", child) == 0
    fin = _finish(p, child)
    assert fin["left_running"] == [] and "left_running_error" not in fin


def test_a_look_that_failed_is_named_as_failed_and_never_as_empty(tmp_path, child, monkeypatch, capsys):
    from seldon.core import own_processes as OWN
    p = make_project(tmp_path)

    def unread():
        raise OWN.TableUnread("ps: refused")
    monkeypatch.setattr(OWN, "table", unread)
    assert S._run([sys.executable, "-c", "pass"], p, p / "s.log", child) == 0, "a failed look ended the session"
    fin = _finish(p, child)
    assert fin["left_running"] is None and "ps: refused" in fin["left_running_error"]
    assert "ps: refused" in capsys.readouterr().err


def test_a_run_whose_environment_is_hidden_is_named_once_it_was_seen_under_its_parent(tmp_path, runs, child,
                                                                                     monkeypatch):
    """`/bin/sh` and `/bin/sleep` show no environment on macOS, and with their parent gone nothing leads to them."""
    from seldon.core import own_processes as OWN
    monkeypatch.setattr(OWN, "LOOK_EVERY_S", 0.1)
    p = make_project(tmp_path)
    pid = runs.folder / "hidden"
    session = ("import subprocess, sys, time; subprocess.Popen(['/bin/sh', '-c', 'echo $$ > ' + sys.argv[1] + "
               "'; sleep 90; :'], start_new_session=True); time.sleep(2)")
    assert S._run([sys.executable, "-c", session, str(pid)], p, p / "s.log", child) == 0
    sh = runs.pid("hidden")
    left = {r["pid"]: r["name"] for r in _finish(p, child)["left_running"]}
    try:
        assert sh in left and "sleep" in left.values(), left
    finally:
        os.killpg(sh, signal.SIGKILL)


def test_named_runs_are_told_to_the_session_that_resumes(tmp_path):
    left = [{"pid": 4242, "started": "2026-12-05T01:04:34Z", "name": "python3.12"}]
    events = [
        {"event_type": D.EVENT_LAUNCHED, "timestamp": "1", "payload": {"task_id": "t", "child_session_id": "c",
                                                                      "scratch": "/scratch/one"}},
        {"event_type": D.EVENT_FINISHED, "timestamp": "2", "event_id": "e", "payload": {
            "task_id": "t", "child_session_id": "c", "outcome": INT.INTERRUPTED, "worktree": ".", "branch": "b",
            "left_running": left}},
        {"event_type": "dispatch_redrive", "timestamp": "3", "payload": {"task_id": "t"}}]

    def git(cwd, *args):
        out = "b" if args[0] == "rev-parse" else "a" * 40 + "\x00subject"
        return subprocess.CompletedProcess(args, 0, out, "")
    said = INT.resume_clause(INT.resume_plan(tmp_path, events, "t", git=git))
    assert all(w in said for w in ("4242", "python3.12", "2026-12-05T01:04:34Z", "/scratch/one")), said
    events[1]["payload"]["left_running"] = []
    assert "still going" not in INT.resume_clause(INT.resume_plan(tmp_path, events, "t", git=git))


# ============================================================================== Part B: a stop that reaches every child

def test_a_session_the_dispatcher_stops_leaves_none_of_its_four_children(tmp_path, runs, child):
    p = make_project(tmp_path)
    runs.start("neighbour", "another-session")
    runs.start("nobodys", None)
    # A command line that only names the session is not the session's.
    runs.start("names_it", "another-session", RUN, f"SELDON_SESSION_ID={child}")
    reaped = []
    _session(p, runs, child, "stay", on_reap=lambda *a: reaped.append(a[-1]),
             inspector=lambda: {"reap": {"why": "x"}} if _written(runs.folder / "ready") else {})
    assert runs.living() == ["names_it", "neighbour", "nobodys"]
    assert reaped == ["SIGTERM"]
    assert _finish(p, child)["left_running"] == []


def test_when_the_process_table_cannot_be_read_the_session_itself_is_still_stopped(tmp_path, runs, child, monkeypatch,
                                                                                capsys):
    from seldon.core import own_processes as OWN
    p = make_project(tmp_path)

    def unread():
        raise OWN.TableUnread("ps: refused")
    monkeypatch.setattr(OWN, "table", unread)
    reaped = []
    _session(p, runs, child, "stay", on_reap=lambda *a: reaped.append(a[-1]),
             inspector=lambda: {"reap": {"why": "x"}} if _written(runs.folder / "ready") else {})
    assert reaped == ["SIGTERM"] and "a run it started may go on" in capsys.readouterr().err


def _own(runs: Runs, child: str, *args, cwd: Path) -> subprocess.CompletedProcess:
    """`seldon dispatch stop-own` as a Bash call of the session `child` runs it."""
    env = {**os.environ, "SELDON_SESSION_ID": child, "PYTHONPATH": str(Path(S.__file__).resolve().parents[2])}
    env.pop("SELDON_PRIMARY_CHECKOUT", None)
    return subprocess.run([sys.executable, "-P", "-m", "seldon", "dispatch", "stop-own", *map(str, args)], cwd=cwd,
                          env=env, capture_output=True, text=True, timeout=120)


def test_stop_own_stops_the_sessions_runs_and_no_other(tmp_path, runs, child):
    p = make_project(tmp_path)
    runs.start("neighbour", "another-session")
    runs.start("parent", child, PARENT, str(runs.folder / "childs"))
    runs.start("second", child)
    runs.pid("childs")
    out = _own(runs, child, cwd=p)
    assert out.returncode == 0, out.stdout + out.stderr
    assert runs.living() == ["neighbour"]


#: What `stop-own` does with no pid.
STOP = ("import os; from seldon.core import own_processes as O; w = O.Watch(os.environ['SELDON_SESSION_ID']); "
        "print([p.pid for p in w.stop(10, among=w.runs).signalled])")
#: A stand-in CLI: a helper in its own group and one in the CLI's (both without `CLAUDE_PID`, as MCP servers are), a run
#: started by an earlier Bash call, then one Bash call that starts a run beside the stop itself.
CLI = f"""
import os, subprocess, sys, time
d = sys.argv[1]
at = lambda n: os.path.join(d, n)
start = lambda n, env, **kw: subprocess.Popen([sys.executable, "-c", {RUN!r}, at(n)], env=env, stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL, **kw)
call = {{**os.environ, "CLAUDE_PID": str(os.getpid())}}
start("helper", os.environ)
start("helper_own_group", os.environ, preexec_fn=os.setpgrp)
start("earlier", call, start_new_session=True)
while not all(os.path.exists(at(n)) and open(at(n)).read() for n in ("helper", "helper_own_group", "earlier")):
    time.sleep(0.02)
beside = '{PY} -c "$1" "$2" > /dev/null 2>&1 & while [ ! -s "$2" ]; do sleep 0.1; done; {PY} -c "$3" | cat'
r = subprocess.run(["/bin/sh", "-c", beside, "sh", {RUN!r}, at("beside"), {STOP!r}], env=call, start_new_session=True,
                   stdout=subprocess.PIPE, text=True, timeout=100)
open(at("said"), "w").write(r.stdout)
"""


def test_stop_own_inside_a_bash_call_leaves_the_clis_helpers_and_the_call_itself(tmp_path, runs, child):
    p = make_project(tmp_path)
    env = {**os.environ, "SELDON_SESSION_ID": child, "PYTHONPATH": str(Path(S.__file__).resolve().parents[2])}
    for name in ("SELDON_PRIMARY_CHECKOUT", "CLAUDE_PID"):
        env.pop(name, None)
    cli = subprocess.run([sys.executable, "-c", CLI, str(runs.folder)], cwd=p, env=env, start_new_session=True,
                         capture_output=True, text=True, timeout=120)
    said = (runs.folder / "said")
    assert cli.returncode == 0 and said.exists(), cli.stderr
    text = said.read_text()
    said.unlink()
    assert runs.living() == ["beside", "helper", "helper_own_group"], text
    assert str(runs.pid("earlier")) in text, "its own output was cut off"


def test_stop_own_with_a_pid_stops_that_run_with_its_children_and_leaves_the_others(tmp_path, runs, child):
    p = make_project(tmp_path)
    parent = runs.start("parent", child, PARENT, str(runs.folder / "childs"))
    runs.start("second", child)
    runs.pid("childs")
    out = _own(runs, child, parent, cwd=p)
    assert out.returncode == 0, out.stdout + out.stderr
    assert runs.living() == ["second"]


def test_stop_own_refuses_a_pid_that_is_not_the_sessions(tmp_path, runs, child):
    p = make_project(tmp_path)
    other = runs.start("neighbour", "another-session")
    out = _own(runs, child, other, cwd=p)
    assert out.returncode != 0 and str(other) in out.stderr
    assert runs.living() == ["neighbour"]


def test_stop_own_needs_a_dispatched_session(tmp_path, monkeypatch):
    monkeypatch.delenv("SELDON_SESSION_ID", raising=False)
    out = CliRunner().invoke(S.dispatch_group, ["stop-own"])
    assert out.exit_code != 0 and "SELDON_SESSION_ID" in out.output


def test_a_run_that_ignores_sigterm_is_killed_after_the_grace(runs, child):
    from seldon.core import own_processes as OWN
    pid = runs.start("deaf", child, DEAF)
    out = OWN.Watch(child).stop(grace_s=0.5)
    assert [r.pid for r in out.killed] == [pid] and out.left == []
    assert runs.living() == []


def test_children_are_signalled_before_their_parents(runs, child, monkeypatch):
    from seldon.core import own_processes as OWN
    parent = runs.start("parent", child, PARENT, str(runs.folder / "childs"))
    kid, sent, real = runs.pid("childs"), [], os.kill
    monkeypatch.setattr(OWN.os, "kill", lambda pid, sig: (sent.append(pid), real(pid, sig)))
    OWN.Watch(child).stop(grace_s=5)
    assert sent == [kid, parent]


def test_a_pid_whose_start_is_not_the_recorded_one_is_never_signalled(runs):
    """A pid is given again; a run seen earlier is the same process only while its start time is the same."""
    from seldon.core import own_processes as OWN
    pid = runs.start("reused", None)
    watch = OWN.Watch("a-session-nobody-has")
    watch.known[(pid, "Mon Jan 1 00:00:00 2001")] = "python"
    assert watch.stop(grace_s=0.2).signalled == [] and runs.living() == ["reused"]
    (row,) = [r for r in OWN.table() if r.pid == pid]
    watch.known[row.key] = row.name                             # the control: with its own start time it is stopped
    assert [r.pid for r in watch.stop(grace_s=5).signalled] == [pid] and runs.living() == []


def test_a_stop_never_signals_the_process_that_makes_it_or_its_ancestors(runs, monkeypatch):
    from seldon.core import own_processes as OWN
    rows = {r.pid: r for r in OWN.table()}
    me = rows[os.getpid()]
    watch = OWN.Watch("a-session-nobody-has")
    watch.known.update({me.key: me.name, rows[me.ppid].key: rows[me.ppid].name})
    monkeypatch.setattr(OWN.os, "kill", lambda pid, sig: pytest.fail(f"signalled {pid}"))
    assert os.getpid() not in {r.pid for r in watch.look()} and me.ppid not in {r.pid for r in watch.look()}


# ----------------------------------------------------------------------------------------- a supervisor that died

def _orphan(runs: Runs, child: str) -> tuple:
    proc = subprocess.Popen([sys.executable, "-c", SESSION, str(runs.folder), "stay"], start_new_session=True,
                            env={**os.environ, "SELDON_SESSION_ID": child})
    runs.started.append(proc)
    runs.pid("ready")
    return proc, {"supervising": True, "child_session_id": child, W.SESSION_PGID_FIELD: proc.pid}


@pytest.mark.parametrize("recorded", [True, False], ids=["start recorded", "a lease from before SEL-364"])
def test_a_session_whose_supervisor_died_is_ended_with_its_four_children(runs, child, recorded):
    proc, body = _orphan(runs, child)
    if recorded:
        body[W.SESSION_STARTED_FIELD] = W._process_started(proc.pid)
    assert W._terminate_orphaned_session(body) is True
    assert not _alive(proc.pid) and runs.living() == []


def test_a_process_that_was_given_a_dead_sessions_pid_is_not_ended(runs, child):
    pid = runs.start("stranger", "another-session")
    body = {"supervising": True, "child_session_id": child, W.SESSION_PGID_FIELD: pid}
    assert W._terminate_orphaned_session(body) is False
    assert W._terminate_orphaned_session({**body, W.SESSION_STARTED_FIELD: "Mon Jan 1 00:00:00 2001"}) is False
    assert runs.living() == ["stranger"]


def test_runs_of_a_session_that_had_ended_before_its_supervisor_died_are_named(tmp_path, runs, child):
    p = make_project(tmp_path)
    pid = runs.start("left", child)
    assert W._terminate_orphaned_session({"supervising": True, "child_session_id": child}) is False
    assert runs.living() == ["left"]
    assert [r["pid"] for r in _finish(p, child)["left_running"]] == [pid]


def test_the_signal_guards_refusal_names_the_command():
    said = CT.signal_refusal({"tool_name": "Bash", "cwd": "/", "tool_input": {"command": "pkill -f pytest"}})
    assert "seldon dispatch stop-own" in said
