"""SEL-364: on this machine as it is now, does the reader give any process to two sessions, or reach a supervisor or a
service?  Reads only; signals nothing.  Usage: PYTHONPATH=<seldon> python live_sets.py"""
import time
from seldon.core import own_processes as OWN

rows = OWN.table()
sessions = sorted({s for s in (OWN.session_of(r.pid) for r in rows) if s})
SERVICES = {"launchd", "java", "postgres", "Claude", "WindowServer", "zellij", "tmux"}
sets, t = {}, time.time()
for s in sessions:
    sets[s] = {p.key: p for p in OWN.Watch(s).look()}
took = (time.time() - t) / max(1, len(sessions))
both = [k for i, a in enumerate(sessions) for b in sessions[i + 1:] for k in sets[a].keys() & sets[b].keys()]
hidden = sum(1 for s in sessions for p in sets[s].values() if OWN.session_of(p.pid) is None)
print(f"{len(rows)} processes, {len(sessions)} sessions named in an environment, {took:.2f} s a look")
print("processes a session:", sorted(len(x) for x in sets.values()))
print("found although their environment names no session:", hidden)
print("given to two sessions:", len(both))
print("services given to a session:", sorted({p.name for x in sets.values() for p in x.values()} & SERVICES))
