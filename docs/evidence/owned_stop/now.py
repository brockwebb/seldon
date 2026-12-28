"""What runs on this machine now that a dispatched session started, and has that session finished?

Read only; it signals nothing. A dispatched session's children inherit SELDON_SESSION_ID (`_run`), so `ps -E` names the
session of every process that did not clear its environment. Only that name is taken from an environment, and nothing else
of one is kept or printed.

Usage: PYTHONPATH=. python docs/evidence/owned_stop/now.py <GitHub dir>
"""
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from seldon.core.events import read_events

REPOS = ("seldon", "factory", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "critical-thinking-ai", "icsp_notebook",
         "arnold", "aacps-ai-policy", "red-green-button", "slosh-pipe")
SESSION = re.compile(r"\bSELDON_SESSION_ID=([0-9a-f-]{36})")


def sessions(repo):
    launched, finished = {}, {}
    for e in read_events(repo):
        p = e.get("payload") or {}
        if e["event_type"] == "dispatch_launched":
            launched[p.get("child_session_id")] = (repo.name, Path(p.get("source_file") or "?").stem[:60])
        elif e["event_type"] == "dispatch_finished":
            finished[p.get("child_session_id")] = (e["timestamp"][:19], p.get("outcome"))
    return launched, finished


def main():
    with_env = subprocess.run(["ps", "-axEww", "-o", "pid=,command="], capture_output=True, text=True, errors="replace").stdout
    plain = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,pgid=,etime=,command="], capture_output=True, text=True,
                           errors="replace").stdout
    owner = {}
    for ln in with_env.splitlines():
        m = SESSION.search(ln)
        if m:
            owner[int(ln.split()[0])] = m[1]
    launched, finished = {}, {}
    with ProcessPoolExecutor(6) as pool:
        for a, b in pool.map(sessions, [Path(sys.argv[1]) / r for r in REPOS]):
            launched.update(a)
            finished.update(b)
    print(datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), len(plain.splitlines()), "processes,", len(owner),
          "carry a session id")
    tally = Counter()
    for ln in plain.splitlines():
        pid, ppid, pgid, etime, cmd = ln.split(None, 4)
        sid = owner.get(int(pid))
        if sid is None:
            continue
        where = "finished" if sid in finished else "running" if sid in launched else "not a dispatched session"
        tally[where, launched.get(sid, ("?", sid))] += 1
        if where != "running":
            print(f"  {where}: pid {pid} ppid {ppid} pgid {pgid} up {etime} {launched.get(sid, ('?', sid))} "
                  f"{finished.get(sid)} | {cmd[:140]}")
    for (where, task), n in sorted(tally.items()):
        print(f"{n:4} {where}: {task}")


if __name__ == "__main__":
    main()
