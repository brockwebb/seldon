"""DIAG-004 relaunch (2026-12-09), read-only. Dirty-tree refusals in every registered repository's pass log, whatever
the log is called, grouped into runs of consecutive refusing passes, each laid beside the `dispatch_stuck` events its
store holds for the same span.

Why this exists beside `passlog.py`: that script read only `logs/seldon_dispatch.log`, and squiddy's pass log is
`logs/squiddy_dispatch.log` (ai-readiness-kg's is `airkg_dispatch.log`), so it could not see a squiddy refusal. And
`stuck.py` counts `dispatch_stuck` events, which a pass writes only when it records a streak; a run with refusals in
the log and no event in the store is one that script cannot see either.

A pass is the text from one `=== <time>Z | <name> fire` line to the next. Two refusing passes belong to one run when
no pass that evaluated and refused nothing lies between them. Writes stdout only.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
SINCE = sys.argv[1] if len(sys.argv) > 1 else "2026-12-01T00:00:00Z"
FIRE = re.compile(r"^=== (20\S+Z) \| (\S+) fire")
REFUSAL = re.compile(r"^\s+([0-9a-f?]{1,8}) dirty_tree: ")
DIRTY = re.compile(r"^\s+dirty: (.*)$")
NOTHING = re.compile(r"^dispatch is (\w+); nothing evaluated")
FLIGHT = re.compile(r"in flight|claim_in_flight|launch is running|already running", re.I)
#: How long after a run's last fire line a notice of that pass may be stamped. A pass is seconds long when it
#: launches nothing; ten minutes is two pass intervals and wider than any pass that refused everything.
NOTICE_SLACK_S = 600


def when(stamp):
    """Seconds since the epoch of a `2026-12-09T14:15:56Z` stamp (UTC)."""
    from datetime import datetime, timezone
    return datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()


def store_of(repo):
    for c in (ROOT / repo / ".git" / "seldon" / "events.jsonl", ROOT / repo / "seldon_events.jsonl"):
        if c.exists():
            return c
    return None


def stuck_times(repo):
    store = store_of(repo)
    out = []
    if store is None:
        return out
    with open(store, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"dispatch_stuck"' not in line or "dirty_tree" not in line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if e.get("event_type") == "dispatch_stuck" and (e.get("payload") or {}).get("criterion") == "dirty_tree":
                out.append(e.get("timestamp", "")[:19] + "Z")
    return out


for repo in REPOS:
    logs = sorted((ROOT / repo / "logs" / "dispatch").glob("*_dispatch.*.log")) + sorted(
        p for p in (ROOT / repo / "logs").glob("*_dispatch.log"))
    passes = []
    for log in logs:
        cur = None
        with open(log, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = FIRE.match(line)
                if m:
                    cur = {"at": m.group(1), "refused": set(), "paths": Counter(), "why": None, "flight": False,
                           "log": log.name}
                    passes.append(cur)
                    continue
                if cur is None:
                    continue
                r = REFUSAL.match(line)
                if r:
                    cur["refused"].add(r.group(1))
                d = DIRTY.match(line)
                if d:
                    cur["paths"][d.group(1).strip()[:100]] += 1
                n = NOTHING.match(line)
                if n:
                    cur["why"] = n.group(1)
                if FLIGHT.search(line):
                    cur["flight"] = True
    passes = [p for p in passes if p["at"] >= SINCE]
    passes.sort(key=lambda p: p["at"])
    runs, cur_run = [], None
    for p in passes:
        if p["refused"]:
            if cur_run is None:
                cur_run = [p]
                runs.append(cur_run)
            else:
                cur_run.append(p)
        elif p["why"] is None:  # a pass that evaluated and refused nothing ends the run
            cur_run = None
    events = stuck_times(repo)
    first = passes[0]["at"] if passes else "-"
    print(f"\n{repo}: logs {[l.name for l in logs][-2:]} ({len(logs)} read); passes since {SINCE}: {len(passes)} "
          f"(first {first}); runs of dirty_tree refusals: {len(runs)}")
    for run in runs:
        a, b = run[0]["at"], run[-1]["at"]
        tasks = sorted(set().union(*(p["refused"] for p in run)))
        paths = Counter()
        for p in run:
            paths.update(p["paths"].keys())
        ta, tb = when(a), when(b)
        # A notice is written by its pass, seconds to minutes after the fire line: the run's events are those from
        # its first fire to NOTICE_SLACK_S after its last.
        n_events = sum(1 for t in events if ta <= when(t) <= tb + NOTICE_SLACK_S)
        print(f"  {a} to {b}: {len(run)} pass(es), span {int(tb - ta)} s, {len(tasks)} task(s); "
              f"paths {dict(paths)}; dispatch_stuck dirty_tree events in the store from the first fire to "
              f"{NOTICE_SLACK_S} s after the last: {n_events}")
