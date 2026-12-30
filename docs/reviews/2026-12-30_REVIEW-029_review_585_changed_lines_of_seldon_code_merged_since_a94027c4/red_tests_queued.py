"""REVIEW-029: the tests that show the queued findings, red on b888c1d3. The follow-up task moves them into its own file.

Run from the repository root (they sit outside `tests/`, so its fixtures are named):
`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest -p no:cacheprovider <this file>`
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from seldon.commands import dispatch as S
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
    import threading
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
