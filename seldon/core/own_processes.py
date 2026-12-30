"""The processes a dispatched session started: which they are, and one stop that reaches all of them (SEL-364, AD-034-R81).

A session was known only by its process group, and each run it starts has a group of its own: the Claude CLI gives one to
every Bash call, and seldon's own start line (`controls.START_LINE`) makes one. So a stop missed the runs, and nobody was
told of a run that outlived its session (5 of 2,169 sessions, `docs/evidence/owned_stop/README.md`).

Three facts say that a process is a session's, joined by `Watch.look`:

* its environment holds this session's `SELDON_SESSION_ID`. The kernel gives argv and environment apart, so a command line
  that only names the id does not count. macOS hides the environment of its own programs (`/bin/sh`, `/bin/sleep`);
* it is a child of one that is, or in the process group of one that is. A group holds only what its maker started
  (setpgid(2)), so this finds the hidden shell around a visible test run;
* it was seen as one before, under the same pid and start time. A child whose parent has ended has parent 1 and no way
  back, so the process that waits on the session looks every `LOOK_EVERY_S` and keeps what it saw.

**What it misses:** a run of hidden programs only, whose parent ended between two looks.

Inside a session a run is told from one of the CLI's helpers by where it came from (`Watch._from_calls`, SEL-377): it was
started from a Bash call when it, one of its parents, or a member of its group carries the mark of one. A process that
lacks the mark may have been given a cleaned environment, so the lack alone says nothing. What was once seen as started
from a call stays so when its parents end; the list keeps that too.

A process whose environment names another session is that session's, whoever started it, and nothing is read through it.
The caller and its ancestors are never returned. Names are the kernel's short names; a command line or an environment is
never returned, written or printed, since both hold secrets.

Prior art (read by factory for filing 793d0976): `list_descendants` and `kill_tree` of frankbria/ralph-claude-code (walk
the table, never an ancestor, deepest first, list again, say what is left) and Yeachan-Heo/oh-my-claudecode (a start time
beside each pid, compared before a signal).
"""
from __future__ import annotations

import ctypes
import json
import os
import signal
import struct
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

#: How often the process that waits on a session looks at what it runs. One look takes about 0.08 s of one core with 744
#: processes (measured 2026-12-29), so this is under 1% of one. A shorter one sees more parents before they end.
LOOK_EVERY_S = 10.0
#: A session's helpers (its MCP servers) end moments after it does: what the first look at its end finds is looked at
#: again after this long, and only what is still there is named.
SETTLE_S = 2.0
#: How long SIGKILL is given. A process in an uninterruptible kernel call outlasts any wait, and is then named.
KILL_WAIT_S = 5.0
#: Between two looks of a stop.
STOP_POLL_S = 0.1
PS_TIMEOUT_S = 20

#: Where a watch keeps what it saw, under the project's dispatch log directory: `<child session id>.json`.
SUBDIR = "own"
SESSION_VAR = b"SELDON_SESSION_ID"
#: The Claude CLI sets this, to its own pid, in the environment of its Bash calls and not of its own helpers (seen in
#: 2.1.358). A helper does hold the session's id: the CLI hands its environment on (seen for each one, 2026-12-30).
TOOL_CALL_VAR = b"CLAUDE_PID"
#: REVIEW-030 F-01: a supervisor is started with this set to its session's id, and what it starts inherits it.
SUPERVISOR_VAR = "SELDON_SUPERVISOR_OF"

FIELD = "left_running"
ERROR_FIELD = "left_running_error"


class TableUnread(RuntimeError):
    """The process table could not be read."""


def _say(text: str) -> None:
    try:
        print(text, file=sys.stderr, flush=True)
    except OSError:
        pass            # stderr is a file on the same full disk: nowhere is left to say it, and the stop goes on


@dataclass(frozen=True)
class Proc:
    pid: int
    ppid: int
    pgid: int
    uid: int
    started: str        # as `ps` prints it, in UTC; with the pid it names one process
    name: str

    @property
    def key(self) -> tuple:
        return self.pid, self.started

    def row(self) -> dict:
        """What a record says of it: never its command line."""
        return {"pid": self.pid, "started": _iso(self.started), "name": self.name}


def _iso(started: str) -> str:
    try:
        return datetime.strptime(started, "%a %b %d %H:%M:%S %Y").strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return started


def table() -> list:
    """Every live process, without zombies and without the `ps` that reads them. Raises `TableUnread`."""
    try:
        ps = subprocess.Popen(["ps", "-axo", "pid=,ppid=,pgid=,uid=,stat=,lstart=,ucomm="], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, errors="replace",
                              env={**os.environ, "LC_ALL": "C", "TZ": "UTC"})
    except OSError as exc:
        raise TableUnread(f"ps: {exc}") from exc
    try:
        out, err = ps.communicate(timeout=PS_TIMEOUT_S)
    except subprocess.TimeoutExpired as exc:
        ps.kill()
        ps.communicate()
        raise TableUnread(f"ps gave no answer in {PS_TIMEOUT_S} s") from exc
    if ps.returncode != 0 or not out.strip():
        raise TableUnread(f"ps exited {ps.returncode}: {err.strip()[:200]}")
    rows = []
    for line in out.splitlines():
        f = line.split(None, 10)
        if len(f) < 10:
            raise TableUnread(f"ps printed a line of {len(f)} fields")
        pid = int(f[0])
        if pid > 1 and pid != ps.pid and not f[4].startswith("Z"):
            rows.append(Proc(pid, int(f[1]), int(f[2]), int(f[3]), " ".join(f[5:10]),
                             f[10].strip() if len(f) > 10 else ""))
    return rows


_CTL_KERN, _KERN_PROCARGS2 = 1, 49          # <sys/sysctl.h>
_ARGS_MAX = 1 << 20                         # kern.argmax on macOS
_buffer = None


def _environment(pid: int) -> list:
    """The `NAME=value` strings of a process's environment, as bytes; `[]` when the system does not show it."""
    if sys.platform != "darwin":
        try:
            return Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
        except OSError:
            return []
    global _buffer
    if _buffer is None:
        _buffer = ctypes.create_string_buffer(_ARGS_MAX)
    size = ctypes.c_size_t(_ARGS_MAX)
    mib = (ctypes.c_int * 3)(_CTL_KERN, _KERN_PROCARGS2, pid)
    if ctypes.CDLL(None).sysctl(mib, 3, _buffer, ctypes.byref(size), None, ctypes.c_size_t(0)) or size.value < 4:
        return []
    # argc, the program's path, padding, argv, the environment, an empty string, then the loader's own strings.
    raw = ctypes.string_at(_buffer, size.value)
    argc = struct.unpack("i", raw[:4])[0]
    env = raw[4:].partition(b"\0")[2].lstrip(b"\0").split(b"\0")[argc:]
    return env[:env.index(b"")] if b"" in env else env


def _mark(pid: int) -> tuple:
    """`(session id or None, the pid of the CLI whose Bash call it is from)` from a process's environment. The second is
    empty when it names none, and None when nothing is shown."""
    held = dict(e.split(b"=", 1) for e in _environment(pid) if b"=" in e)
    if not held:
        return None, None
    session = held.get(SESSION_VAR)
    return (session.decode("utf-8", "replace") if session else None), held.get(TOOL_CALL_VAR, b"").decode("utf-8", "replace")


def session_of(pid: int) -> str | None:
    """The session a process's environment names, or None when it names none or is not shown."""
    return _mark(pid)[0]


def group_of_supervisor(pgid: int, session_id: str) -> bool:
    """Whether a live member of the process group carries the mark of this session's supervisor. One is enough: a number
    names one group at a time. A program of the system's own hides its environment on macOS, so a group of those alone
    is not shown to be anyone's. Raises `TableUnread`."""
    mark = f"{SUPERVISOR_VAR}={session_id}".encode()
    return any(mark in _environment(p.pid) for p in table() if p.pgid == pgid)


def _lineage(by_pid: dict, pid: int) -> list:
    """`pid` and its ancestors, nearest first."""
    out = []
    while pid in by_pid and pid not in out:
        out.append(pid)
        pid = by_pid[pid].ppid
    return out


def _closure(rows: list, seeds, *, barred=(), groups=lambda p: False) -> set:
    """`seeds`, their children, and the members of the group of each one `groups` admits, and theirs; not through a
    `barred` one."""
    kids, members = {}, {}
    for r in rows:
        kids.setdefault(r.ppid, []).append(r.pid)
        members.setdefault(r.pgid, []).append(r.pid)
    by_pid = {r.pid: r for r in rows}
    out, todo = set(), [s for s in seeds if s in by_pid]
    while todo:
        pid = todo.pop()
        if pid in out or pid in barred:
            continue
        out.add(pid)
        todo += kids.get(pid, [])
        if groups(by_pid[pid]):
            todo += members[by_pid[pid].pgid]
    return out


@dataclass
class Stopped:
    """What a stop did: what it sent SIGTERM, what it then sent SIGKILL, and what still runs."""
    signalled: list = field(default_factory=list)
    killed: list = field(default_factory=list)
    left: list = field(default_factory=list)


@dataclass
class Division:
    """What a caller inside a session finds of it: its runs, the CLI's own helpers, and what is in the group of the
    caller's own shell call (`| tail` is), each a list of `Proc`; and the pids of the caller and its ancestors."""
    runs: list
    helpers: list
    call: list
    above: frozenset


class Watch:
    """One session's processes. `known` is what was seen: `{(pid, start time): name}`, read from `path` when given, and
    written back there unless `keep` is false (the reader is not the process that waits on the session). `from_call` holds
    those of them that were started from a Bash call.

    The file is a help and never a condition (REVIEW-029 F-01): one that cannot be read or written is said on stderr, and
    the look goes by the process table. `unread` then holds why it was not read, for what a finish says, and `absent` says
    that there was none: only the caller knows whether there should be one. A look that finds nothing writes an empty list,
    and a list that cannot be brought up to date is emptied (`_disown`), so neither reads as the other (REVIEW-030 F-05)."""

    def __init__(self, session_id: str, path: Path | None = None, keep: bool = True):
        self.session_id, self.path, self.keep, self.known = session_id, path, keep, {}
        self.from_call: set = set()
        self._marks: dict = {}
        self._saved: tuple | None = None        # what the file holds, as far as this watch wrote it
        self.unread: str | None = None
        self.absent = False
        self.stopped = Stopped()
        self._unwritten = False
        if path is not None:
            try:
                text = path.read_text(encoding="utf-8")
                if not text:
                    raise ValueError("emptied by a supervisor that could not write what it saw")
                seen = json.loads(text)["seen"]
                self.known = {(int(r["pid"]), r["started"]): r["name"] for r in seen}
                # A list written before SEL-377 does not say it.
                self.from_call = {(int(r["pid"]), r["started"]) for r in seen if r.get("from_call")}
            except FileNotFoundError:
                self.absent = True
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                self.unread = f"{path}: {type(exc).__name__}: {exc}"
                _say(f"the list of session {session_id[:8]}'s processes was not read, and a run only it names is missed "
                     f"({self.unread})")

    def add(self, pid: int) -> None:
        """Note a process as the session's: the session itself, as it is started."""
        self.known.update({r.key: r.name for r in table() if r.pid == pid})
        self._save()

    def look(self) -> list:
        """The session's live processes now, deepest first; what is found is kept in `known`."""
        return self._own(table())

    def _own(self, rows: list) -> list:
        by_pid = {r.pid: r for r in rows}
        me = _lineage(by_pid, os.getpid())
        self._marks = {r.pid: _mark(r.pid) for r in rows if r.uid == os.getuid()}
        named = {pid: m[0] for pid, m in self._marks.items() if m[0]}
        # The caller's groups are not the session's to widen by: a session started without a group of its own shares one.
        shared = {by_pid[p].pgid for p in me}
        others = {p for p, s in named.items() if s != self.session_id}
        reached = _closure(rows, [p for p, s in named.items() if s == self.session_id]
                           + [r.pid for r in rows if r.key in self.known],
                           barred=others, groups=lambda p: p.pgid not in shared)
        called = self._from_calls(rows, reached, others, shared)
        found = sorted((by_pid[p] for p in reached - set(me)), key=lambda r: (-len(_lineage(by_pid, r.pid)), r.pid))
        self.known = {r.key: r.name for r in found}
        self.from_call = {r.key for r in found if r.pid in called}
        self._save()
        return found

    def _from_calls(self, rows: list, reached: set, others: set, shared: set) -> set:
        """Those of `reached` that were started from a Bash call of the CLI: each that carries the mark of one or was
        seen as such before, with its children and its group. Never through the CLI itself or the CLI's own group, where
        its helpers are."""
        marked = {p: self._marks[p][1] for p in reached if self._marks.get(p, (None, None))[1]}
        clis = {p for p in reached if str(p) in marked.values() and p not in marked}
        kept = shared | {r.pgid for r in rows if r.pid in clis}
        seeds = [r.pid for r in rows if r.pid in reached and (r.key in self.from_call or r.pid in marked)]
        return reached & _closure(rows, seeds, barred=others | clis, groups=lambda p: p.pgid not in kept)

    def _save(self) -> None:
        if self.path is None or not self.keep or (self.known, self.from_call) == self._saved:
            return
        try:
            self._write()
        except OSError as exc:
            first, self._unwritten = not self._unwritten, True
            if first:
                _say(f"the list of session {self.session_id[:8]}'s processes was not written ({self.path}: "
                     f"{type(exc).__name__}: {exc})")
            self._disown(first)

    def _disown(self, say: bool) -> None:
        """The list on disk is older than what was seen: empty it, or remove it, so that no reader takes it as current. An
        existing file can be emptied in a folder that takes no new one, and on most full disks."""
        self._saved = None
        why = []
        for undo in (lambda: os.truncate(self.path, 0), self.path.unlink):
            try:
                return undo()
            except (FileNotFoundError, NotADirectoryError):
                return None
            except OSError as exc:
                why.append(f"{type(exc).__name__}: {exc}")
        if say:
            _say(f"{self.path} is out of date and could not be emptied or removed ({'; '.join(why)})")

    def _write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        part = self.path.with_suffix(".part")
        part.write_text(json.dumps({"child_session_id": self.session_id, "seen": [
            {"pid": pid, "started": started, "name": name, "from_call": (pid, started) in self.from_call}
            for (pid, started), name in sorted(self.known.items())]})
            + "\n", encoding="utf-8")
        part.replace(self.path)
        self._saved = (dict(self.known), set(self.from_call))

    def forget(self) -> None:
        if self.path is not None:
            try:
                self.path.unlink(missing_ok=True)
            except OSError as exc:
                _say(f"{self.path} was not removed ({type(exc).__name__}: {exc})")

    def left(self) -> list:
        """The session has ended: what it started and still runs, after its helpers have had `SETTLE_S` to end."""
        if not self.look():
            return []
        time.sleep(SETTLE_S)
        return self.look()

    def runs(self) -> list:
        """For a caller inside the session: `look()` without the CLI's own helpers and without the call the caller is
        itself part of (`| tail` is in it), which a stop would cut off."""
        return self.divide().runs

    def divide(self) -> Division:
        """`look()` for a caller inside the session, sorted into the session's runs and what is not to be stopped.

        A helper is in the CLI's own group; or it was not started from a Bash call, shows an environment without the mark
        of one, and holds the session's id or is the CLI's own child; or it is a child, or in the group, of such a one.
        A process that shows neither the id nor the mark was given a cleaned environment by somebody: a run."""
        rows = table()
        own, by_pid = self._own(rows), {r.pid: r for r in rows}
        me = _lineage(by_pid, os.getpid())
        inside = [p for p in me if self._marks.get(p, (None, None))[0] == self.session_id]
        cli = inside[-1] if len(inside) > 1 else None
        cli_group = by_pid[cli].pgid if cli else None
        shared = {by_pid[p].pgid for p in me}
        in_a_call = bool(self._marks.get(os.getpid(), (None, None))[1])

        def is_helper(r: Proc) -> bool:
            if r.pgid == cli_group:
                return True
            session, call = self._marks.get(r.pid, (None, None))
            return in_a_call and r.key not in self.from_call and call == "" and (session is not None or r.ppid == cli)

        def spread(procs: list, barred=()) -> set:
            return _closure(rows, [r.pid for r in procs], barred=barred, groups=lambda p: p.pgid not in shared)

        helpers = spread([r for r in own if is_helper(r)],
                         {r.pid for r in own if r.key in self.from_call and r.pgid != cli_group})
        call = spread([r for r in own if r.pgid == by_pid[os.getpid()].pgid]) - helpers
        return Division(runs=[r for r in own if r.pid not in helpers | call],
                        helpers=[r for r in own if r.pid in helpers],
                        call=[r for r in own if r.pid in call], above=frozenset(me))

    def stop(self, grace_s: float, target: int | None = None, among=None) -> Stopped:
        """Stop what `among()` lists (by default all of the session's), or `target` with every child: SIGTERM deepest
        first, up to `grace_s` for them to end, SIGKILL, and a last look at what is left. What starts meanwhile is
        listed by the next look and signalled too. A process is one process by its `key`: when its parent ends it has
        another parent, and it is not signalled again for that (SEL-377). Raises `TableUnread` before a signal it cannot
        place; `stopped` then holds what was signalled until then (REVIEW-030 F-03)."""
        among = among or self.look
        mine: set = set()

        def now() -> list:
            found = among()
            if target is None:
                return found
            by_pid = {r.pid: r for r in found}
            seeds = [r.pid for r in found if r.key in mine or (not mine and r.pid == target)]
            pids = _closure(found, seeds, groups=lambda p: p.pgid == p.pid)
            mine.update(by_pid[p].key for p in pids)
            return [r for r in found if r.pid in pids]

        out = self.stopped = Stopped()
        for sig, seconds, sent in ((signal.SIGTERM, grace_s, out.signalled), (signal.SIGKILL, KILL_WAIT_S, out.killed)):
            end = time.monotonic() + seconds
            while True:
                found = now()
                if not found:
                    return out
                done = {r.key for r in sent}
                self._signal([r for r in found if r.key not in done], sig, sent)
                if time.monotonic() >= end:
                    break
                time.sleep(STOP_POLL_S)
        out.left = now()
        return out

    @staticmethod
    def _signal(procs: list, sig, sent: list) -> None:
        """Signal each, when the table read just before still shows its pid with its start time. One that may not be
        signalled (another user's) stays listed, so the last look names it."""
        if not procs:
            return
        current = {r.key for r in table()}
        for p in procs:
            if p.key not in current:
                continue
            try:
                os.kill(p.pid, sig)
            except (ProcessLookupError, PermissionError):
                continue
            sent.append(p)


# ------------------------------------------------------------------------------------------------ what a finish says

#: What the look at a session's end found, until its finish is written: the same process does both.
_ENDED: dict = {}


def line(rows: list) -> str:
    return ", ".join(f"{r['pid']} ({r['name']}, since {r['started']})" for r in rows)


def note_end(session_id: str, read) -> dict:
    """Keep `{left_running: rows}` of `read()` (a list of `Proc`) for the session's finish; `[]` when nothing is left. A
    look that failed is None with its error beside it, never raised and never `[]`."""
    try:
        _ENDED[session_id] = {FIELD: [p.row() for p in read()]}
    except Exception as exc:                                        # noqa: BLE001 - recorded on the finish
        note_error(session_id, exc)
    return _ENDED[session_id]


def note_error(session_id: str, exc: Exception) -> None:
    _ENDED[session_id] = {FIELD: None, ERROR_FIELD: f"{type(exc).__name__}: {str(exc)[:300]}"}


def noted(session_id: str) -> dict:
    """What this process has already noted for the session's finish, which is not written yet."""
    return dict(_ENDED.get(session_id, {}))


def finish_fields(session_id: str | None) -> dict:
    """What the finish of this session says, once; nothing for a finish with no session's end behind it (a re-gate)."""
    return _ENDED.pop(session_id, {})
