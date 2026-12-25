"""DIAG-014: how many dispatched sessions ran at once on the machine, per UTC day, and the load each launch recorded.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/sessions_at_once.py [<from day YYYY-MM-DD>] [<now ISO>]

Read-only. For every repository of factory's registry (read with factory's own `plan_page.read_registry` and
`plan_page.event_log_of`), each session is the stretch from a `dispatch_launched` to the `dispatch_finished` of the
same `child_session_id` (a session with no finish yet runs to <now>, one launched more than --max-h hours ago with no
finish is left out and counted). Every launch and finish also records the machine's one-minute load (`load1`,
`load1_end`) and `cpu_count`.

Per day: session-hours in all repositories, the mean number running at once (session-hours / 24), the most running
at once, the session-hours of each repository, and the median and highest load recorded at that day's launches.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
FACTORY = ROOT / "factory"
MAX_H = 12.0          # an unfinished launch older than this is a session that died without a finish event
sys.path.insert(0, str(FACTORY / "scripts"))
import plan_page as pp  # noqa: E402


def ts(s: str) -> datetime:
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)


def main() -> int:
    since = sys.argv[1] if len(sys.argv) > 1 else "0000"
    now = ts(sys.argv[2]) if len(sys.argv) > 2 else datetime.now(timezone.utc)
    pcfg = pp.load_config(FACTORY / "scripts/plan_page.yaml")
    spans, loads, cpus, notes, left_out = [], defaultdict(list), set(), [], 0
    for name, _label in pp.read_registry(FACTORY / pcfg["registry"]):
        path = FACTORY if name == pcfg["self_name"] else ROOT / name
        try:
            store = pp.event_log_of(path, pcfg.get("event_log_default", "seldon_events.jsonl"))
        except Exception as exc:          # a repository with no store is named, never passed over
            notes.append(f"{name}: its store could not be found ({type(exc).__name__}: {exc})")
            continue
        if not Path(store).is_file():
            notes.append(f"{name}: no store at {store}")
            continue
        open_, bad = {}, 0
        for line in Path(store).open():
            try:
                ev = json.loads(line)
                at = ts(ev["timestamp"])
            except (ValueError, KeyError):
                bad += 1
                continue
            et, p = ev.get("event_type"), ev.get("payload") or {}
            # an old event with no session id is keyed by its task: one launch of a task at a time
            sid = p.get("child_session_id") or p.get("task_id")
            if et == "dispatch_launched":
                open_[sid] = at
                if isinstance(p.get("load1"), (int, float)):
                    loads[f"{at:%Y-%m-%d}"].append(float(p["load1"]))
                if p.get("cpu_count"):
                    cpus.add(p["cpu_count"])
            elif et == "dispatch_finished" and sid in open_:
                spans.append((open_.pop(sid), at, name))
        for a in open_.values():
            if (now - a).total_seconds() / 3600 <= MAX_H:
                spans.append((a, now, name))
            else:
                left_out += 1
        if bad:
            notes.append(f"{name}: {bad} line(s) of its store did not parse")
    hours, per_repo, edges = defaultdict(float), defaultdict(lambda: defaultdict(float)), defaultdict(list)
    for a, b, name in spans:
        cur = a
        while cur < b:
            day_end = (cur + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            end = min(b, day_end)
            day = f"{cur:%Y-%m-%d}"
            h = (end - cur).total_seconds() / 3600
            hours[day] += h
            per_repo[day][name] += h
            edges[day] += [(cur, 1), (end, -1)]
            cur = end
    print(f"sessions of every registered repository; read to {now:%Y-%m-%dT%H:%M:%SZ}; cpu_count on record: "
          f"{sorted(cpus)}; {left_out} launch(es) with no finish older than {MAX_H:.0f} h left out")
    print("day        | session-hours | mean at once | most at once | load at launch: median, highest (n) | "
          "session-hours by repository")
    for day in sorted(hours):
        if day < since:
            continue
        n = peak = 0
        for _, d in sorted(edges[day], key=lambda e: (e[0], e[1])):
            n += d
            peak = max(peak, n)
        span_h = 24.0 if day != f"{now:%Y-%m-%d}" else (now - now.replace(hour=0, minute=0, second=0, microsecond=0)
                                                       ).total_seconds() / 3600
        ld = loads.get(day) or []
        lds = f"{statistics.median(ld):6.1f}, {max(ld):6.1f} ({len(ld)})" if ld else "-"
        by = ", ".join(f"{k} {v:.1f}" for k, v in sorted(per_repo[day].items(), key=lambda kv: -kv[1]))
        print(f"{day} | {hours[day]:13.1f} | {hours[day] / span_h:12.2f} | {peak:12d} | {lds:<35} | {by}")
    for n in notes:
        print(f"note: {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
