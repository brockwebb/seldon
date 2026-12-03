"""DIAG-001 (read-only): each idle-slot interval of factory in the count, laid beside what the record shows ended it.

usage: episodes.py <silent_intervals.csv> <factory path> <pmset log text file>
Prints markdown: one row per `idle_slot_with_candidates` interval of factory, with
  - the count's own fields (start, end, hours, reasons, ended_by);
  - the machine's sleep inside the interval (pmset -g log: Sleep .. next Wake/DarkWake), in hours;
  - the acts the event store holds between the interval's last idle pass and its end that could free the queue:
    a build task's finish, a state change by an actor other than the dispatcher, a `precedes` link by a person's
    thread, and the launch that ended it.
Then session durations of factory's build tasks, and the Exclusive marks of the task files of the window.
"""
import csv
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import passes as P  # noqa: E402


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def sleeps(path):
    out, start = [], None
    rx = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4}) (Sleep|Wake|DarkWake)\s{2,}")
    for line in open(path, encoding="utf-8", errors="replace"):
        m = rx.match(line)
        if not m:
            continue
        at = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S %z").astimezone(timezone.utc)
        if m.group(2) == "Sleep":
            start = start or at
        elif start:
            out.append((start, at))
            start = None
    return out


def overlap(a, b, spans):
    return sum(max(0.0, (min(b, e) - max(a, s)).total_seconds()) for s, e in spans) / 3600.0


def main():
    rows = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"))
            if r["kind"] == "idle_slot_with_candidates" and r["repo"] == "factory"]
    repo = Path(sys.argv[2])
    slp = sleeps(sys.argv[3])
    events, names, check_in = [], {}, re.compile(r"OODA-")
    for line in open(repo / "seldon_events.jsonl", encoding="utf-8", errors="replace"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        p = e.get("payload") or {}
        if e.get("event_type") == "artifact_created" and p.get("artifact_type") == "ResearchTask":
            pr = p.get("properties") or {}
            names[p["artifact_id"]] = (pr.get("name") or "").split(" ")[0]
        events.append(e)
    passes = P.read(repo)

    def code(tid):
        return names.get(tid) or str(tid)[:8]

    print("## 1. Every idle-slot interval of factory in the 14-day count, beside what the record shows ended it\n")
    print("| # | start (Z) | end (Z) | hours | top reasons (count) | count's `ended_by` | asleep (h) | what the record shows between the last idle pass and the end |")
    print("|---:|---|---|---:|---|---|---:|---|")
    for n, r in enumerate(rows, 1):
        a, b = ts(r["start"]), ts(r["end"])
        idle = [p for p in passes if r["start"] <= p["at"] < r["end"] and any("nothing launched (" in x for x in p["body"])]
        last = ts(idle[-1]["at"]) if idle else a
        acts = []
        for e in events:
            at = e.get("timestamp") or ""
            if not at or not (last < ts(at) <= b + timedelta(seconds=150)):
                continue
            p, k, actor = e.get("payload") or {}, e.get("event_type"), e.get("actor")
            if k == "dispatch_finished":
                t = code(p.get("task_id"))
                if not check_in.match(t):
                    acts.append(f"{at[11:16]} {t} finished ({p.get('outcome') or p.get('merge') or 'exit ' + str(p.get('exit_code'))})")
            elif k == "artifact_state_changed" and actor not in ("dispatcher",) and p.get("artifact_type") == "ResearchTask":
                acts.append(f"{at[11:16]} {code(p.get('artifact_id'))} set {p.get('to_state')} by {actor}")
            elif k == "link_created" and p.get("rel_type") == "precedes" and actor == "desktop":
                acts.append(f"{at[11:16]} {code(p.get('from_id'))} set to precede {code(p.get('to_id'))} by {actor}")
            elif k == "dispatch_launched":
                t = code(p.get("task_id"))
                if not check_in.match(t):
                    acts.append(f"{at[11:16]} {t} launched")
        print(f"| {n} | {r['start'][5:16]} | {r['end'][5:16]} | {float(r['hours']):.2f} | {r['reason']} | {r['ended_by']} | "
              f"{overlap(a, b, slp):.2f} | {'; '.join(dict.fromkeys(acts)) or 'nothing but check-ins and the dispatcher’s own records'} |")

    print("\n## 2. How long factory's build sessions run (launch to finish, since 2026-12-01T10:00Z)\n")
    launched, durs = {}, []
    for e in events:
        at = e.get("timestamp") or ""
        if at < "2026-12-01T10:00":
            continue
        p = e.get("payload") or {}
        t = p.get("task_id")
        if e.get("event_type") == "dispatch_launched":
            launched[t] = ts(at)
        elif e.get("event_type") == "dispatch_finished" and t in launched and not check_in.match(code(t)):
            durs.append(((ts(at) - launched.pop(t)).total_seconds() / 3600.0, code(t)))
    d = sorted(x for x, _ in durs)
    q = lambda f: d[min(len(d) - 1, int(f * len(d)))]  # noqa: E731  (the same nearest-rank rule age_watch.percentile uses)
    over = sum(1 for x in d if x > 0.551)
    print(f"- build sessions finished: {len(d)}; median {q(0.5):.2f} h, p80 {q(0.8):.2f} h, longest {d[-1]:.2f} h")
    print(f"- sessions longer than the point to look for `idle_slot:exclusive` (0.551 h): {over} of {len(d)} ({100 * over / len(d):.0f}%)")

    print("\n## 3. The Exclusive mark in factory's task files dated 2026-12-01 to 2026-12-03 (addenda, RESULTs and filings apart)\n")
    tally = {}
    for f in sorted((repo / "cc_tasks").glob("2026-12-0[123]_*.md")):
        if "_ADDENDUM_" in f.name or f.name.endswith("_RESULT.md"):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")[:6000]
        if re.search(r"^\*\*Kind:\*\*\s*filing", text, re.M):
            continue
        m = re.search(r"^\*\*Exclusive:\*\*\s*(\w+)", text, re.M)
        mark = (m.group(1).lower() if m else "absent")
        stem = re.sub(r"^\d{4}-\d\d-\d\d_", "", f.name)
        kind = "check-in (OODA, lane)" if stem.startswith("OODA-") else "REVIEW" if stem.startswith("REVIEW-") else \
            "DIAG" if stem.startswith("DIAG-") else "build or page task"
        tally.setdefault(kind, {}).setdefault(mark, []).append(stem.split("_")[0])
    print("| kind of task | Exclusive: yes | Exclusive: no | no mark |")
    print("|---|---:|---:|---:|")
    for kind, t in sorted(tally.items()):
        print(f"| {kind} | {len(t.get('yes', []))} | {len(t.get('no', []))} | {len(t.get('absent', []))} |")
    b = tally.get("build or page task", {})
    print(f"\nBuild or page tasks marked `Exclusive: yes`: {', '.join(b.get('yes', []))}")


if __name__ == "__main__":
    main()
