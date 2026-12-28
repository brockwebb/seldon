"""A second method, from other records (read only): work written after its session's last line.

1. Every event of the 11 stores that carries a dispatched session's id, against the last time in that
   session's log.  2. Every squiddy test-run record (`~/.cache/squiddy/record_pass/*/progress.json`),
   against the session whose log names the commit it ran on.
"""
import collections, csv, datetime as dt, glob, json, os, re, sys
from multiprocessing import Pool
from scan import FULL, HEAD, REPOS, ROOT, SINCE

TS = re.compile(r'"timestamp": ?"(2026-[0-9T:.-]+Z)"')
SID = re.compile(r'"session_id": ?"([0-9a-f-]{36})"')
SELDON_SID = re.compile(r"SELDON_SESSION_ID=([0-9a-f-]{36})")
GRACE = 2  # seconds: a log line and an event written together


def when(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def ends(path):
    """(repo, task, launched, {ids}, last time) of each session in one log, and the short commits it names."""
    out, seg = [], None
    for line in open(path, errors="replace"):
        if line.startswith("=== "):
            m = HEAD.match(line)
            if m:
                seg = [path.split("/GitHub/")[1].split("/")[0], os.path.basename(path)[:-4], m.group(1)[:19], set(), "", ""]
                if m.group(1) >= SINCE:
                    out.append(seg)
        elif seg:
            if line[:1] == "{":
                for m in TS.finditer(line):
                    seg[4] = max(seg[4], m.group(1))
                if len(seg[3]) < 2:
                    seg[3] |= set(SID.findall(line)[:1])
                if "EXIT=" not in seg[5] and '"subtype":"init"' in line[:60]:
                    seg[5] = ""
            elif line.startswith("EXIT="):
                seg[5] = line.strip()
    return out


if __name__ == "__main__":
    fs = [p for r in REPOS for p in glob.glob(f"{ROOT}/{r}/logs/dispatch/*.log")
          if not p.endswith((".supervisor.log", ".red_alone.log", ".gate.log")) and os.path.getmtime(p) > 1796083200]
    with Pool(4) as pool:
        S = [s for o in pool.imap_unordered(ends, fs, 8) for s in o if s[4]]
    byid = {}
    print("sessions with a last time:", len(S))
    if sys.argv[1:] == ["events"]:
        from seldon.core.events import read_events
        seen, late = collections.Counter(), []
        for r in REPOS:
            for e in read_events(f"{ROOT}/{r}"):
                if (e.get("timestamp") or "") < SINCE:
                    continue
                p = e.get("payload") or {}
                if e["event_type"] == "session_identity" and p.get("child_session_id"):
                    s = [s for s in S if s[0] == r and abs((when(s[2] + "Z") - when(e["timestamp"])).total_seconds()) < 5]
                    if len(s) == 1:             # the log's header and this event are written together
                        byid[p["child_session_id"]] = s[0]
        for r in REPOS:
            for e in read_events(f"{ROOT}/{r}"):
                s = byid.get(e.get("session_id")) if (e.get("timestamp") or "") >= SINCE else None
                # the supervisor writes these four itself once the session is over (stop gate, main's re-gate, limit looks)
                # and a session with no exit line is still running, or a restart took it with everything it started
                if s and s[5] and e["actor"] != "dispatcher" and e["event_type"] not in ("stop_gate", "gate_run", "limit_look", "limit_outcome"):
                    seen["events under a session's id"] += 1
                    d = (when(e["timestamp"]) - when(s[4])).total_seconds()
                    if d > GRACE:
                        late.append((s[0], s[1][:60], s[4][:19], round(d), s[5], r, e["event_type"], e["actor"]))
        print("sessions tied to their id in the stores:", len({id(v) for v in byid.values()}))
        print(dict(seen), "| later than the session's last line:", len(late), "in", len({x[:3] for x in late}), "sessions")
        for x in sorted(late):
            print("  ", *x)
    else:
        runs = []
        for p in glob.glob(os.path.expanduser("~/.cache/squiddy/record_pass/*/progress.json")):
            d = json.load(open(p))
            if (d.get("started_utc") or "") >= SINCE:
                runs.append(d)
        logs = [p for p in fs if "/squiddy/" in p]
        rx = re.compile("|".join(sorted({d["commit"][:8] for d in runs})))
        names = collections.defaultdict(set)
        for p in logs:
            for m in set(rx.findall(open(p, errors="replace").read())):
                names[m].add(os.path.basename(p)[:-4])
        # only a session that started such a run itself: the dispatcher runs some on main on its own schedule
        began = {(r["repo"], r["task"]) for r in csv.DictReader(open(FULL)) if "record-pass" in r["command"]}
        told = late = 0
        for d in sorted(runs, key=lambda d: d["started_utc"]):
            a, b = when(d["started_utc"]), when(d["updated_utc"])
            own = [s for s in S if (s[0], s[1]) in began and s[1] in names[d["commit"][:8]] and when(s[2] + "Z") <= a <= when(s[4])]
            if not own:
                continue
            told += 1
            over = (b - when(own[0][4])).total_seconds()
            if over > GRACE:
                late += 1
                print("  ", own[0][1][:60], "ended", own[0][4][:19], own[0][5], "| run", d["commit"][:8], "went on", round(over), "s;", d.get("state"))
        print("test runs since", SINCE, len(runs), "| tied to a session:", told, "| went on after it:", late)
