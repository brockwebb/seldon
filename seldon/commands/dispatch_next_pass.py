"""SEL-296: a finish starts the next pass; the five-minute tick is what an idle machine waits for.

launchd is still the loop and `dispatch once` is still the pass (DN-006). Only when the next pass starts is changed. The
process that finished a task, a pass or a worktree supervisor, starts one detached helper (`request`). The helper
(`seldon dispatch next-pass`, hidden) waits until launchd's job is not running and asks launchd to run it (`ask`).

**Why the command asks, and the wrapper does not loop.** AD-037-R26: a process moves to a new release only by ending. So
the next pass has to be a new process that starts through the wrapper and the `seldon` console script, which read the
credentials, the log's rotation, the release link and the stop files again. Both ways could do that. But a build finishes
in a detached supervisor in every repository that runs more than one at a time, and a check-in does in any, with the
wrapper long gone; a loop in the wrapper would never see those. And two repositories run copies of the wrapper. The
command is the one thing all nine share.

**What bounds it.** Only a finish that took a task off the queue asks (`took_a_task_off_the_queue`), so each start is paid
for by one task, and the queue is finite. launchd also keeps 10 s between two starts of a job (its default
ThrottleInterval; `kickstart` waits it out: `docs/evidence/next_pass_at_a_finish/launchd.md`). A pass that finishes nothing
asks for nothing, so the chain ends at the first one.

The new pass decides for itself what is eligible. The process that finished cannot: after a merge of seldon's own code it
runs the code before the merge (AD-037-R29).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import click

import seldon
from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import stations as QS

#: The helper's output, in the project's `log_dir`: one line for each request.
LOG_FILE = "next_pass.log"
#: Seconds between two looks at the job. A look is one `launchctl print`, about 30 ms.
POLL_S = 1.0
#: A `launchctl` call that has not answered by now is given up. `kickstart` itself waits up to 10 s (ThrottleInterval).
LAUNCHCTL_TIMEOUT_S = 60
#: Finishes, besides a landing, of a session that did its work and whose task is now blocked. No other outcome counts: a
#: launch that failed, was cut off, was stopped or met the usage limit can have a cause the next launch would meet too.
BLOCKED_AFTER_WORK = ("merge_blocked", "stop_gate_unpassed")

#: The finishes this process recorded (`dispatch._emit`), for `request` to read once its work is over.
_finishes: list = []


def forget() -> None:
    """A pass begins: what an earlier one in this process finished is not its own."""
    _finishes.clear()


def note_finish(payload: dict) -> None:
    _finishes.append(payload)


def took_a_task_off_the_queue(payload: dict, events: list) -> bool:
    """Whether this `dispatch_finished` ended a launch's work: its branch landed, or the task was blocked after a session
    that ended well, for the first time. A pass gates kept work again, and a second block of the same launch takes nothing
    off the queue: were it to count, a branch that stays red would start pass after pass."""
    if QS.finish_landed(payload):
        return True
    if payload.get("outcome") not in BLOCKED_AFTER_WORK or payload.get("exit_code") != 0:
        return False
    child = payload.get("child_session_id")
    return sum(1 for e in events if e.get("event_type") == D.EVENT_FINISHED
               and (e.get("payload") or {}).get("child_session_id") == child) <= 1


def request(project_dir: Path, cfg: dict) -> bool:
    """Called last by a process that may have finished a task, its leases released. Starts the helper when it did, and
    returns whether it was started. A project that declares no `launchd_label` has no job to ask for."""
    from seldon.core.events import read_events
    done = list(_finishes)
    forget()
    label = cfg.get("launchd_label")
    if not done or not label:
        return False
    events = read_events(project_dir)
    if not any(took_a_task_off_the_queue(p, events) for p in done):
        return False
    try:
        _spawn(Path(project_dir), cfg, label)
    except OSError as exc:
        # The finish is recorded and pushed; the tick starts the next pass, as it did before SEL-296.
        click.echo(f"next pass: NOT asked for ({type(exc).__name__}: {exc}); it starts at the next tick", err=True)
        return False
    click.echo("next pass: asked for, since a task finished (SEL-296)")
    return True


def _spawn(project_dir: Path, cfg: dict, label: str) -> None:
    """The helper, detached. It holds none of this process's output: the wrapper waits for its pipe to close, and the
    helper waits for the wrapper to end."""
    from seldon.commands import dispatch_worktree as W
    log = D.config_path(project_dir, cfg["log_dir"]) / LOG_FILE
    log.parent.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, "-P", "-m", "seldon", "dispatch", "next-pass", "--label", label,
            "--wait-s", str(cfg["poll_interval_s"])]
    with log.open("a", encoding="utf-8") as out:
        subprocess.Popen(argv, cwd=project_dir, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                         env=W.supervisor_env(Path(seldon.__file__).resolve().parent.parent, os.environ),
                         start_new_session=True)


def launchctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["launchctl", *args], capture_output=True, text=True, timeout=LAUNCHCTL_TIMEOUT_S)


#: A field of the job itself in `launchctl print`: one tab deep. Its nested blocks have a `state` too, two deep.
_FIELD = re.compile(r"^\t(state|runs|working directory) = (.*)$", re.M)


def job(target: str) -> dict | None:
    """`{running, runs, directory}` of a launchd job, or None when it is not loaded."""
    r = launchctl("print", target)
    if r.returncode != 0:
        return None
    f = dict(_FIELD.findall(r.stdout))
    return {"running": f.get("state") == "running", "runs": int(f.get("runs") or 0),
            "directory": f.get("working directory")}


def ask(label: str, project_dir: Path, wait_s: float) -> str:
    """Start the job once it is not running; return what became of it, in words.

    launchd drops a request made while the job runs, so this waits for the pass that is on to end. It gives up after
    `wait_s`, one interval: from there the tick does the same. A start that is not its own ends the wait as well, because
    that pass began after the finish."""
    target = f"gui/{os.getuid()}/{label}"
    first, deadline = None, time.monotonic() + wait_s
    while True:
        now = job(target)
        if now is None:
            return f"{label} is not loaded; nothing to start"
        if not now["directory"] or Path(now["directory"]).resolve() != Path(project_dir).resolve():
            # A clone or a copy carries the same seldon.yaml, so the same label: never start the real one's job from it.
            return f"{label} runs in {now['directory']}, not here; left alone"
        first = first or now
        if now["runs"] > first["runs"]:
            return f"{label}: a pass had already started since the finish"
        if not now["running"]:
            r = launchctl("kickstart", "-p", target)
            if r.returncode != 0:
                return (f"{label}: NOT started (launchctl kickstart exited {r.returncode}: "
                        f"{' '.join((r.stderr or r.stdout).split())[:200]}); the tick starts it")
            return f"{label}: started, pid {r.stdout.strip() or '?'}"
        if time.monotonic() >= deadline:
            return f"{label}: still running after {wait_s:g} s; the tick starts the next pass"
        time.sleep(POLL_S)


@S.dispatch_group.command("next-pass", hidden=True)
@click.option("--label", required=True, help="dispatch.launchd_label")
@click.option("--wait-s", type=float, required=True, help="how long to wait for the running pass: dispatch.poll_interval_s")
def next_pass_command(label, wait_s):
    """Ask launchd for the next pass once the one that is on has ended. Started by a finish; not for operators."""
    try:
        said = ask(label, Path.cwd(), wait_s)
    except subprocess.TimeoutExpired as exc:
        said = f"{label}: NOT started ({exc}); the tick starts it"
    click.echo(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {said}")
