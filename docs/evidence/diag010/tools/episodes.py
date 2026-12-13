"""DIAG-010 evidence (copied from docs/evidence/diag007/tools/episodes.py and given one more letter, `u`, for a
pass held by the machine's usage-limit record: seldon AD-038-R54, the line `usage limit: ... nothing is launched until
then`). The rest is DIAG-007's text, with its paths changed to this directory.

DIAG-007 evidence, step 2: each wait of factory's build queue laid beside what factory's passes did during it.

Read-only. Usage (from the task's worktree):

    /opt/anaconda3/bin/python docs/evidence/diag010/tools/episodes.py <factory checkout> <seldon checkout> <since ISO Z>

Reads:
- factory's pass log and its rotations (logs/*_dispatch.log, logs/dispatch/*_dispatch.*.log);
- factory's event store (<checkout>/.git/seldon/events.jsonl): task names, launches, finishes;
- seldon's event store: `gate_run` records with call site `scheduled`, and `gate_reach_recorded` records;
- the evidence directory's silent_intervals_14d.csv (the count's rows) and family_events.json (family_rows.py);
- factory `state/age_watch.json` (the point to look).

Writes episodes.md (the tables) and episodes.json (the counts) into the evidence directory, and prints the counts.

How an episode is read. A wait of a one-slot queue runs from a moment (a build's finish, a registration, a release)
to the next build launch. Each pass that fired inside it and did not launch the build is a LOST pass, and is classed
by what it printed:

  a   stop      `dispatch is stop_file` or `dispatch is disabled` (ADDENDUM 01 (a))
  b   sched     `scheduled gate: running the full gate` (ADDENDUM 01 (b)); also when the launching pass ran it first
  t   trial     `release trial: running the full gate` (AD-037-R34; the same shape as b, not named by an addendum)
  d   lease     `refused: environment_in_flight` or `lease held by` (ADDENDUM 02 (d)), with the holder's phase
  L   lane      the pass launched only a coordination-lane task (a check-in, under a supervisor) and no build
                (seldon AD-038-R40: "this pass ends and the next may launch a build")
  n   nothing   `nothing eligible` / `nothing launched` with no build launched (premise waits, unmet waits-on, dirt)
  x   crash     `=== rc=<not 0>`
  o   other     none of the above
  c   a foreground session of another build overlapped the wait (ADDENDUM 01 (c)); in a one-slot repository this is
      the tail of the pass whose build's finish began the wait (its merge round), counted in seconds
  e   the wait overlapped a seldon scheduled gate run or reach-table record (ADDENDUM 03 (e))
"""
import csv
import glob
import json
import re
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
HEADER_RE = re.compile(r"^=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \| ")
LAUNCH_RE = re.compile(r"^launching ([0-9a-f]{8}) (\S+)")
LANE_RE = re.compile(r"^lane: launching ([0-9a-f]{8}) beside")
REFUSED_RE = re.compile(r"^refused: ([a-z_]+)(?:: (\S+): .*?task (\S+), phase (\w+))?")
NOTHING_RE = re.compile(r"^nothing (eligible|launched)")
SCHED_S_RE = re.compile(r"^scheduled gate: (pass|fail\w*|red) in (\d+) s")
ORDER = "abtdLnxo"


def ts(s):
    if not s:
        return None
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else ""


def read_tasks(repo: Path):
    """id8 -> {name, code, lane}; and the launches (time, id8)."""
    tasks, launches = {}, []
    with open(repo / ".git/seldon/events.jsonl") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            t, p = ev.get("event_type"), ev.get("payload") or {}
            if t == "artifact_created" and p.get("artifact_type") == "ResearchTask":
                name = (p.get("properties") or {}).get("name") or ""
                m = re.match(r"^([A-Z][A-Z0-9]*-\d+[A-Za-z0-9]*)", name)
                tasks[p["artifact_id"][:8]] = {"name": name, "code": m.group(1) if m else p["artifact_id"][:8],
                                               "lane": bool(re.match(r"^OODA-\d+", name))}
            elif t == "dispatch_launched":
                launches.append((ts(ev["timestamp"]), (p.get("task_id") or "")[:8]))
    return tasks, launches


def read_passes(repo: Path, tasks: dict):
    files = sorted(glob.glob(str(repo / "logs/dispatch/*_dispatch.*.log"))) + sorted(glob.glob(str(repo / "logs/*_dispatch.log")))
    passes, seen = [], set()
    for f in files:
        cur = None
        for ln in Path(f).read_text(errors="replace").splitlines():
            m = HEADER_RE.match(ln)
            if m:
                at = ts(m.group(1))
                cur = None
                if at not in seen:
                    seen.add(at)
                    cur = {"at": at, "fg": [], "bg": [], "lane_beside": [], "flags": set(), "pre": set(), "rc": None,
                           "refused": None, "nothing": False, "sched_s": None, "lines": 0}
                    passes.append(cur)
                continue
            if cur is None:
                continue
            cur["lines"] += 1
            launched_build = bool(cur["fg"]) or any(not tasks.get(i, {}).get("lane") for i in cur["bg"])
            m = LAUNCH_RE.match(ln)
            if m:
                (cur["bg"] if "(supervisor pid" in ln else cur["fg"]).append(m.group(1))
                continue
            m = LANE_RE.match(ln)
            if m:
                cur["lane_beside"].append(m.group(1))
                continue
            flag = None
            if ln.startswith("dispatch is stop_file") or ln.startswith("dispatch is disabled"):
                flag = "a"
            elif ln.startswith("scheduled gate: running the full gate"):
                flag = "b"
            elif ln.startswith("release trial: running the full gate"):
                flag = "t"
            elif ln.startswith("usage limit: "):
                flag = "u"
            elif ln.startswith("refused: ") or ln.startswith("lease held by"):
                m = REFUSED_RE.match(ln)
                cur["refused"] = ((m.group(1), m.group(2) or "", m.group(3) or "", m.group(4) or "") if m
                                  else ("lease_held", "", "", ""))
                flag = "d" if cur["refused"][0] in ("environment_in_flight", "lease_held") else "o"
            elif NOTHING_RE.match(ln):
                cur["nothing"] = True
            elif ln.startswith("=== rc="):
                cur["rc"] = ln[7:].strip()
            m = SCHED_S_RE.match(ln)
            if m:
                cur["sched_s"] = int(m.group(2))
            if flag:
                cur["flags"].add(flag)
                if not launched_build:
                    cur["pre"].add(flag)
    passes.sort(key=lambda p: p["at"])
    for i, p in enumerate(passes):
        p["next"] = passes[i + 1]["at"] if i + 1 < len(passes) else None
        builds = p["fg"] + [i_ for i_ in p["bg"] if not tasks.get(i_, {}).get("lane")]
        p["builds"] = builds
        p["lane_only"] = bool(p["bg"]) and not builds
    return passes, [Path(f).name for f in files]


def lost_class(p) -> str:
    """The letters for a pass that fired inside a wait and launched no build (a pass can earn several: a release
    trial's gate and then only a check-in is `tL`)."""
    got = "".join(f for f in "abtud" if f in p["flags"])
    if p["rc"] not in (None, "0"):
        got += "x"
    if p["lane_only"]:
        got += "L"
    if not got and p["nothing"]:
        got = "n"
    return got or "o"


def seldon_scheduled(repo: Path):
    spans = []
    with open(repo / ".git/seldon/events.jsonl") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            t, p = ev.get("event_type"), ev.get("payload") or {}
            end = ts(ev.get("timestamp"))
            if t == "gate_run" and p.get("call_site") == "scheduled":
                start = ts(p.get("started_at")) or (end - timedelta(seconds=float(p.get("seconds") or 0)))
                spans.append((start, end, f"gate_run scheduled {p.get('tier')} {p.get('outcome')} {p.get('seconds')} s"))
            elif t == "gate_reach_recorded":
                secs = float(p.get("seconds") or 0)
                spans.append((end - timedelta(seconds=secs), end, f"gate_reach_recorded {secs:.0f} s"))
    return spans


def main() -> int:
    factory, seldon, since = Path(sys.argv[1]), Path(sys.argv[2]), ts(sys.argv[3])
    tasks, launches = read_tasks(factory)
    passes, files = read_passes(factory, tasks)
    sched = seldon_scheduled(seldon)
    cache = json.loads((factory / "state/age_watch.json").read_text())
    look = cache["by_category"]["queue_not_moving"]["look_h"]
    out, res = [], {}
    say = out.append
    say("# Each wait of factory's build queue beside what factory's passes did during it\n")
    say(f"Pass log files read: {files}; passes {len(passes)}, first {iso(passes[0]['at'])}, last "
        f"{iso(passes[-1]['at'])}. Window from {iso(since)}. Point to look {look} h "
        f"({look * 60:.1f} min; factory state/age_watch.json, computed {cache['computed_at']}).\n")

    win = [p for p in passes if p["at"] >= since and p["next"]]
    gaps = [(p["next"] - p["at"]).total_seconds() for p in win]
    quick = [g for p, g in zip(win, gaps) if not p["fg"] and not p["flags"] & {"b", "t"}]
    poll = statistics.median(quick)
    say("## 1. The pass cadence in the window\n")
    say(f"- Passes: {len(win)}. Fire to next fire, passes that held nothing in the foreground: median {poll:.0f} s "
        f"({poll / 60:.1f} min), p80 {sorted(quick)[int(0.8 * (len(quick) - 1))]:.0f} s, n {len(quick)}.")
    say(f"- The point to look is {look * 3600 / poll:.2f} polls.")
    kinds = Counter()
    for p in win:
        kinds["launched a build in the foreground" if p["fg"] else
              "launched a build under a supervisor" if p["builds"] else
              {"a": "stopped", "b": "ran the scheduled gate and launched no build",
               "t": "ran a release trial's gate and launched no build", "d": "refused whole for a lease",
               "u": "held by the machine's usage-limit record",
               "L": "launched only a check-in", "n": "nothing eligible or launched", "x": "crashed",
               "o": "other"}[lost_class(p)[0]]] += 1
    say("\n| what the pass did | passes |")
    say("|---|---|")
    for k, n in kinds.most_common():
        say(f"| {k} | {n} |")
    res["passes"] = {"n": len(win), "poll_s": poll, "by_kind": dict(kinds)}
    by_day = {}
    for p in win:
        d = iso(p["at"])[:10]
        c = by_day.setdefault(d, Counter())
        c["passes"] += 1
        c["lease"] += 1 if "d" in p["flags"] else 0
        c["lane_only"] += 1 if p["lane_only"] else 0
        c["stopped"] += 1 if "a" in p["flags"] else 0
        c["fg"] += 1 if p["fg"] else 0
    say("\n| day | passes | launched a build | refused whole for a lease | launched only a check-in | stopped |")
    say("|---|---|---|---|---|---|")
    for d in sorted(by_day):
        c = by_day[d]
        say(f"| {d} | {c['passes']} | {c['fg']} | {c['lease']} | {c['lane_only']} | {c['stopped']} |")
    res["by_day"] = {d: dict(c) for d, c in by_day.items()}

    def read(a, b):
        """What the passes did inside the wait [a, b]."""
        holder = next((p for p in reversed(passes) if p["at"] <= a), None)
        inside = [p for p in passes if a < p["at"] <= b]
        # the pass that ended the wait: the last one inside that launched a build; passes before it are lost
        last = max((i for i, p in enumerate(inside) if p["builds"]), default=None)
        lost = inside if last is None else inside[:last]
        ender = None if last is None else inside[last]
        letters = " ".join(lost_class(p) for p in lost)
        tags = set(letters.replace(" ", ""))
        if ender:
            tags |= {f for f in ender["pre"] if f in "bt"}
        first = inside[0]["at"] if inside else None
        # (c): the foreground session whose pass was still running at the wait's start
        c_s = 0.0
        if holder and holder["fg"] and holder["next"] and holder["next"] > a and first:
            c_s = (first - a).total_seconds()
        e = [what for s, e_, what in sched if s < b and e_ > a]
        if e:
            tags.add("e")
        named = [p["refused"] for p in lost if p["refused"]]
        return {"lost": letters, "n_lost": len(lost), "tags": tags, "to_first_fire_s": (first - a).total_seconds()
                if first else None, "in_last_pass_s": (b - ender["at"]).total_seconds() if ender else None,
                "holder_fg": bool(holder and holder["fg"]), "tail_s": c_s, "e": e, "refused": named,
                "ender_pre": "".join(sorted(ender["pre"])) if ender else "", "ender": bool(ender),
                "sched_s": next((p["sched_s"] for p in inside if p["sched_s"]), None)}

    with open(HERE / "silent_intervals_14d.csv", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["repo"] == "factory" and r["kind"] == "queue_not_moving"
                and ts(r["start"]) >= since]
    items = []
    for r in rows:
        a, b = ts(r["start"]), ts(r["end"])
        items.append({"row": r, "a": a, "b": b, "h": float(r["hours"]), "r": read(a, b)})

    def table(title, sel):
        n = len(sel)
        say(f"\n**{title}: {n} rows, {sum(i['h'] for i in sel):.1f} counted hours.**\n")
        if not n:
            return {}
        c = Counter()
        for i in sel:
            for tg in i["r"]["tags"] or {"none"}:
                c[tg] += 1
        lost = Counter(min(i["r"]["n_lost"], 4) for i in sel)
        tf = [i["r"]["to_first_fire_s"] for i in sel if i["r"]["to_first_fire_s"] is not None]
        tl = [i["r"]["in_last_pass_s"] for i in sel if i["r"]["in_last_pass_s"] is not None]
        say(f"- Lost passes inside the wait: none {lost[0]}, one {lost[1]}, two {lost[2]}, three {lost[3]}, four or "
            f"more {lost[4]}.")
        say(f"- Start to the first pass that fired: median {statistics.median(tf):.0f} s, max {max(tf):.0f} s (n "
            f"{len(tf)}). Inside the launching pass, fire to launch: median {statistics.median(tl):.0f} s, max "
            f"{max(tl):.0f} s (n {len(tl)})." if tf and tl else "- No pass fired inside these waits.")
        say("- Waits with one or more lost pass of each kind (a wait can have several): "
            + "; ".join(f"{k} {c[k]}" for k in list(ORDER) + ["e", "none"] if c[k]) + ".")
        return {"n": n, "lost": dict(lost), "tags": dict(c),
                "first_fire_median_s": statistics.median(tf) if tf else None,
                "last_pass_median_s": statistics.median(tl) if tl else None}

    say("\n## 2. The count's factory `queue_not_moving` rows since the window's start, by length\n")
    say("Letters: a stop, b scheduled gate, t release trial's gate, d refused whole for a lease, L launched only a "
        "check-in, u held by the machine's usage-limit record, n nothing eligible, x crashed, o other, e overlapped a "
        "seldon scheduled run.")
    res["rows_past"] = table(f"Longer than the point to look ({look} h)", [i for i in items if i["h"] > look])
    res["rows_within"] = table("At or under the point to look", [i for i in items if i["h"] <= look])
    for day0, label in (("2026-12-08T22:00:00Z", "since the stop's lift (2026-12-08T22:56Z)"),):
        d0 = ts(day0)
        res["rows_past_since_lift"] = table(f"Longer than the point, {label}",
                                            [i for i in items if i["h"] > look and i["a"] >= d0])
        res["rows_within_since_lift"] = table(f"At or under the point, {label}",
                                              [i for i in items if i["h"] <= look and i["a"] >= d0])

    say("\n### Every row longer than the point to look\n")
    say("| start | end | counted h | ended by | to first fire, s | lost passes | in the launching pass, s (ran first) "
        "| holders the refused passes named | seldon scheduled run overlapped |")
    say("|---|---|---|---|---|---|---|---|---|")
    for i in items:
        if i["h"] <= look:
            continue
        r = i["r"]
        named = "; ".join(sorted({f"{x[0]}: {x[1]} task {x[2]} phase {x[3]}" for x in r["refused"]}))
        say(f"| {iso(i['a'])} | {iso(i['b'])} | {i['h']:.2f} | {i['row']['ended_by'][:24]} | "
            f"{r['to_first_fire_s'] if r['to_first_fire_s'] is not None else ''} | {r['lost'] or '-'} | "
            f"{r['in_last_pass_s'] if r['in_last_pass_s'] is not None else 'none'} ({r['ender_pre'] or '-'}) | "
            f"{named} | {'; '.join(r['e'])} |")

    events = json.loads((HERE / "family_events.json").read_text())
    say("\n## 3. The family's events as the watch counts them (family_rows.md section 4)\n")
    say("An event made of a raise ends at the raise; the wait itself is the count's row with the same start (within "
        "5 s), read to its own end. An event with no such row is read to the event's end.\n")
    say("| # | start | raised or ended | the wait's end | counted h | to first fire, s | lost passes | in the "
        "launching pass, s (ran first) | holders named by the refused passes | e |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    ev_res = []
    for n, e in enumerate(events, 1):
        a, b = ts(e["start"]), ts(e["end"])
        row = next((i for i in items if abs((i["a"] - a).total_seconds()) <= 5), None)
        if row:
            a, b2, h, r = row["a"], row["b"], row["h"], row["r"]
        else:
            b2, h, r = b, None, read(a, b)
        named = "; ".join(sorted({f"{x[0]}: {x[1]} task {x[2]} phase {x[3]}" for x in r["refused"]}))
        say(f"| {n} | {e['start']} | {e['end']} | {iso(b2)}{'' if row else ' (no row)'} | "
            f"{f'{h:.2f}' if h is not None else ''} | {r['to_first_fire_s'] if r['to_first_fire_s'] is not None else ''} "
            f"| {r['lost'] or '-'} | {r['in_last_pass_s'] if r['in_last_pass_s'] is not None else 'none'} "
            f"({r['ender_pre'] or '-'}) | {named} | {'; '.join(r['e'])} |")
        ev_res.append({"n": n, "start": e["start"], "made_of": e["made_of"], "row": bool(row), "lost": r["lost"],
                       "tags": sorted(r["tags"]), "ender_pre": r["ender_pre"]})
    res["events"] = ev_res
    for label, sel in (("events 1 to 14 (the task's count)", ev_res[:14]), ("events 15 on (after filing)", ev_res[14:])):
        c = Counter()
        for e in sel:
            for tg in e["tags"] or ["none"]:
                c[tg] += 1
        say(f"\n- Of {label}, {len(sel)}: " + "; ".join(f"{k} {c[k]}" for k in list(ORDER) + ["e", "none"] if c[k]) + ".")
        res[f"event_tags {label}"] = dict(c)

    say("\n## 4. seldon's scheduled runs on record\n")
    say(f"- {len(sched)} record(s): " + ("; ".join(f"{iso(s)} to {iso(e_)} {what}" for s, e_, what in sched) or "none") + ".")
    res["seldon_scheduled"] = [(iso(s), iso(e_), what) for s, e_, what in sched]
    (HERE / "episodes.md").write_text("\n".join(out) + "\n")
    (HERE / "episodes.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k not in ("events", "by_day")}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
