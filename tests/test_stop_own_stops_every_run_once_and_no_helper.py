"""SEL-377 (REVIEW-029 F-04, F-05, F-06): `stop-own` stops every run of the session, once, and no helper of the CLI.

A helper was known by the mark its environment lacks, so one child started with a cleaned environment hid the run it
belonged to; and a process was compared by its whole row, so one whose parent had ended was taken for another.

Every process here is real, is started by this file and is stopped by its own pid (the `runs` fixture). No Neo4j.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
from pathlib import Path

from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import own_processes as OWN
from tests.dispatch_scaffold import make_project
from tests.test_a_sessions_own_runs_are_named_and_stopped import (  # noqa: F401
    LIVES_S, PY, RUN, STOP, _own, child, runs)

#: A run whose child has a cleaned environment, as `subprocess.run(..., env={"PATH": ...})` in a test gives it.
CLEANED = f"import subprocess, sys; subprocess.Popen([sys.executable, '-c', {RUN!r}, sys.argv[2]], env={{'PATH': '/usr/bin:/bin'}}); " + RUN
#: A stand-in CLI: a helper with a group of its own, a run an earlier Bash call started, then a Bash call that stops.
CLI = f"""
import os, subprocess, sys, time
d = sys.argv[1]
at = lambda n: os.path.join(d, n)
quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
call = {{**os.environ, "CLAUDE_PID": str(os.getpid())}}
subprocess.Popen([sys.executable, "-c", {RUN!r}, at("helper")], preexec_fn=os.setpgrp, **quiet)
subprocess.Popen([sys.executable, "-c", {CLEANED!r}, at("earlier"), at("cleaned")], env=call, start_new_session=True, **quiet)
while not all(os.path.exists(at(n)) and open(at(n)).read() for n in ("helper", "earlier", "cleaned")):
    time.sleep(0.02)
r = subprocess.run(["/bin/sh", "-c", '{PY} -c "$1" | cat', "sh", {STOP!r}], env=call, start_new_session=True,
                   stdout=subprocess.PIPE, text=True, timeout=100)
sys.stdout.write(r.stdout)
"""


def test_f04_a_run_with_a_child_of_cleaned_environment_is_stopped(tmp_path, runs, child):  # noqa: F811
    env = {**os.environ, "SELDON_SESSION_ID": child, "PYTHONPATH": str(Path(S.__file__).resolve().parents[2])}
    env.pop("CLAUDE_PID", None)
    cli = subprocess.run([sys.executable, "-c", CLI, str(runs.folder)], cwd=tmp_path, env=env, start_new_session=True,
                         capture_output=True, text=True, timeout=120)
    assert cli.returncode == 0, cli.stderr
    assert runs.living() == ["helper"], f"signalled {cli.stdout.strip()}"


def test_f05_a_child_that_outlives_its_parent_is_signalled_once(runs, child):  # noqa: F811
    """Its parent ends at once, so its parent becomes 1, and the same process looks like a new one."""
    slow = ("import os, signal, sys, time\n"
            "def bye(*a):\n    time.sleep(1); os._exit(0)\n"
            "signal.signal(signal.SIGTERM, bye)\n"
            f"open(sys.argv[1], 'w').write(str(os.getpid())); time.sleep({LIVES_S}); time.sleep({LIVES_S})")
    parent = f"import subprocess, sys; subprocess.Popen([sys.executable, '-c', {slow!r}, sys.argv[2]]); " + RUN
    runs.start("parent", child, parent, str(runs.folder / "slow"))
    pid = runs.pid("slow")
    threading.Thread(target=runs.started[-1].wait, daemon=True).start()
    out = OWN.Watch(child).stop(grace_s=10)
    assert [p.pid for p in out.signalled].count(pid) == 1, out.signalled


def test_f06_stop_own_with_the_pid_of_a_helper_refuses(tmp_path, runs, child, monkeypatch):  # noqa: F811
    """`stop-own`'s help: "It never signals ... the CLI's own helpers"."""
    p = make_project(tmp_path)
    monkeypatch.delenv("CLAUDE_PID", raising=False)
    helper = runs.start("helper", child)                        # started as the CLI starts one: without the mark
    monkeypatch.setenv("CLAUDE_PID", "1")                       # and the caller is a Bash call
    out = _own(runs, child, helper, cwd=p)
    assert runs.living() == ["helper"], out.stdout + out.stderr
    assert out.returncode != 0 and str(helper) in out.stderr


# ------------------------------------------------------------------------------- what the three findings leave open

#: A stand-in CLI for the real command. It starts two helpers with groups of their own (one was given a cleaned
#: environment) and a run whose two children have groups of their own and lack the mark: one keeps the session's id, one
#: keeps nothing. The process that waits on a session looks once, as it does every 10 s; then the run's first process
#: ends, and nothing in the table leads to its children. Last, one Bash call: argv[2], with `stop-own` as `$0`, a program
#: that starts a run as `$1` and the folder as `$2`.
REAL = f"""
import os, subprocess, sys, time
from pathlib import Path
from seldon.core import own_processes as O
d, script, path = sys.argv[1:4]
at = lambda n: os.path.join(d, n)
quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
bare = {{"PATH": "/usr/bin:/bin"}}
call = {{**os.environ, "CLAUDE_PID": str(os.getpid())}}
two = ("import os, subprocess, sys, time\\n"
       "kept = {{k: v for k, v in os.environ.items() if k != 'CLAUDE_PID'}}\\n"
       "for name, env in ((sys.argv[1], {{'PATH': '/usr/bin:/bin'}}), (sys.argv[2], kept)):\\n"
       "    subprocess.Popen([sys.executable, '-c', sys.argv[3], name], env=env, start_new_session=True)\\n"
       "time.sleep({LIVES_S})")
subprocess.Popen([sys.executable, "-c", {RUN!r}, at("helper")], preexec_fn=os.setpgrp, **quiet)
subprocess.Popen([sys.executable, "-c", {RUN!r}, at("bare_helper")], preexec_fn=os.setpgrp, env=bare, **quiet)
first = subprocess.Popen([sys.executable, "-c", two, at("bare_run"), at("unmarked_run"), {RUN!r}], env=call,
                         start_new_session=True, **quiet)
while not all(os.path.exists(at(n)) and open(at(n)).read() for n in ("helper", "bare_helper", "bare_run", "unmarked_run")):
    time.sleep(0.02)
O.Watch(os.environ["SELDON_SESSION_ID"], Path(path)).look()
first.kill(); first.wait()
r = subprocess.run(["/bin/sh", "-c", script, sys.executable, {RUN!r}, d], env=call, start_new_session=True,
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=100)
sys.stdout.write(r.stdout)
sys.exit(r.returncode)
"""
STOP_OWN = '"$0" -P -m seldon dispatch stop-own'


def _call(tmp_path, runs, child, script: str) -> subprocess.CompletedProcess:  # noqa: F811
    """`script` as one Bash call under the stand-in CLI, in a project of its own."""
    p = make_project(tmp_path)
    path = S.own_processes_path(D.config_path(p, D.load_dispatch_config(p)["log_dir"]), child)
    env = {**os.environ, "SELDON_SESSION_ID": child, "PYTHONPATH": str(Path(S.__file__).resolve().parents[2])}
    for name in ("SELDON_PRIMARY_CHECKOUT", "CLAUDE_PID"):
        env.pop(name, None)
    return subprocess.run([sys.executable, "-c", REAL, str(runs.folder), script, str(path)], cwd=p, env=env,
                          start_new_session=True, capture_output=True, text=True, timeout=120)


def _line(out: str, starts: str) -> str:
    (line,) = [ln for ln in out.splitlines() if ln.startswith(starts)]
    return line


def test_runs_whose_parents_ended_are_stopped_and_what_is_spared_is_named(tmp_path, runs, child):  # noqa: F811
    out = _call(tmp_path, runs, child, STOP_OWN + " | cat")
    assert runs.living() == ["bare_helper", "helper"], out.stdout + out.stderr
    pids = {n: str(runs.pid(n)) for n in ("bare_run", "unmarked_run", "helper", "bare_helper")}
    stopped = re.findall(r"(\d+) \(", _line(out.stdout, "stopped:"))
    assert sorted(stopped) == sorted([pids["bare_run"], pids["unmarked_run"]]), out.stdout
    helpers = _line(out.stdout, "left alone, the CLI's own helpers:")
    assert pids["helper"] in helpers and pids["bare_helper"] in helpers
    assert "(cat," in _line(out.stdout, "left alone, in this command's own shell call:")


def test_nothing_was_running_is_not_said_when_something_was_spared(tmp_path, runs, child):  # noqa: F811
    out = _call(tmp_path, runs, child, f"{STOP_OWN} > /dev/null; {STOP_OWN}")
    assert out.returncode == 0, out.stdout + out.stderr
    assert "nothing was running" not in out.stdout and _line(out.stdout, "stopped:") == "stopped: none"
    assert str(runs.pid("helper")) in out.stdout


def test_nothing_was_running_is_said_when_it_is_so(tmp_path, runs, child):  # noqa: F811
    out = _own(runs, child, cwd=make_project(tmp_path))
    assert out.returncode == 0 and out.stdout.splitlines()[-1] == "stopped: nothing was running", out.stdout + out.stderr


BESIDE = '"$0" -c "$1" "$2/beside" > /dev/null 2>&1 & while [ ! -s "$2/beside" ]; do sleep 0.1; done; '


def test_a_run_in_the_same_shell_call_is_stopped_when_its_pid_names_it(tmp_path, runs, child):  # noqa: F811
    out = _call(tmp_path, runs, child, BESIDE + STOP_OWN + " $! | cat")
    assert runs.living() == ["bare_helper", "bare_run", "helper", "unmarked_run"], out.stdout + out.stderr
    assert str(runs.pid("beside")) in _line(out.stdout, "stopped:"), "its own output was cut off"


def test_the_shell_a_stop_runs_under_is_refused_with_no_advice_to_stop_its_group(tmp_path, runs, child):  # noqa: F811
    out = _call(tmp_path, runs, child, STOP_OWN + " $$; echo still here")
    assert "runs under" in out.stdout and "kill --" not in out.stdout and "still here" in out.stdout, out.stdout
    assert runs.living() == ["bare_helper", "bare_run", "helper", "unmarked_run"]
