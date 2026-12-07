"""SEL-179 step 5 and 6: the three sensors for seldon running two tasks at once, counted from the event store.

Read-only, zero tokens. Run it the same way before and after a change to `dispatch.max_parallel`; nothing in it is a
stop, alert or check-in (stop condition 4 of the task, AD-037 ADDENDUM 10's return rule is the project's own record).

    python docs/evidence/sel179/sensors.py --store <primary>/.git/seldon/events.jsonl \
        --tasks <primary>/cc_tasks --since 2026-11-30T16:00:00Z --until 2026-12-07T16:00:00Z

What it counts (UTC; a "launch interval" is a `dispatch_launched` to the next `dispatch_finished` of the same task,
or to `--until` when none has followed):

(a) **Code-changing pairs.** Pairs of launch intervals of two different tasks that overlap in time, split by whether
    both tasks change code. A task changes no code when every entry of its `**Touches:**` header lies under
    `docs/evidence/` or `docs/design/` (SEL-179 step 3); a task with no `Touches` header, or whose file is not found,
    counts as code-changing. Any "both code-changing" pair refutes `prediction.md`.
(b) **Red gates.** `gate_run` events at call sites `merge_gate` and `regate` whose `outcome` is not `pass`, over all
    such gates: the rate with every red, and the rate leaving out reds whose `failed_files` are all in
    `LOAD_SENSITIVE` (SEL-179 ADDENDUM 01, from SEL-172's RESULT). A red confined to that list while another task's
    launch interval overlapped the gate is "attributable to load" (the refutation condition); `load1_start` and
    `load1_end` are printed where the store has them.
(c) **Merges refused for the other lane's change.** `dispatch_finished` with outcome `merge_blocked` whose launch
    interval overlapped another task's interval that ended `merged` before it: main moved under it by the other lane.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

#: SEL-179 ADDENDUM 01: the test files SEL-172 recorded going red only under load (its RESULT, step 3 "Units that did
#: not pass", steps 4 and 5). A red gate whose failures all lie here is the known load-sensitive class.
LOAD_SENSITIVE = frozenset({
    "tests/test_dispatch_first_article.py",
    "tests/test_sel040_interrupted_session_resumed.py",
    "tests/test_sel041_gate_call_sites.py",
    "tests/test_sel054_identity_and_controls.py",
    "tests/test_sel054_launch_path.py",
    "tests/test_dispatch_notify.py",
    "tests/test_sel013r_answers_files_its_return.py",
    "tests/test_sel042_stopped_session_never_merges.py",
    "tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py",
})
#: SEL-179 step 3: the only paths a second-slot task may touch.
READ_ONLY_PREFIXES = ("docs/evidence/", "docs/design/")
GATE_SITES = ("merge_gate", "regate")
_TOUCHES = re.compile(r"^\*\*Touches:\*\*\s*(.+)$", re.M)


def ts(text: str) -> datetime:
    return datetime.fromisoformat(str(text).replace("Z", "+00:00")).astimezone(timezone.utc)


def changes_code(tasks_dir: Path, source_file: str) -> bool:
    path = tasks_dir / Path(source_file).name
    if not path.is_file():
        return True
    m = _TOUCHES.search(path.read_text(encoding="utf-8"))
    if not m:
        return True
    entries = [x.strip().strip("`") for x in m.group(1).split(",") if x.strip()]
    return not entries or not all(e.startswith(READ_ONLY_PREFIXES) for e in entries)


def intervals(events: list, until: datetime) -> list[dict]:
    open_: dict = {}
    out = []
    for e in events:
        p = e.get("payload") or {}
        tid = p.get("task_id")
        if e.get("event_type") == "dispatch_launched" and tid:
            open_[tid] = {"task": tid, "file": p.get("source_file") or "", "start": ts(e["timestamp"]),
                          "load1": p.get("load1")}
        elif e.get("event_type") == "dispatch_finished" and tid in open_:
            iv = open_.pop(tid)
            out.append({**iv, "end": ts(e["timestamp"]), "outcome": p.get("outcome"),
                        "merge": p.get("merge") if isinstance(p.get("merge"), dict) else {}})
    out += [{**iv, "end": until, "outcome": None, "merge": {}} for iv in open_.values()]
    return out


def overlaps(a: dict, b: dict) -> bool:
    return a["task"] != b["task"] and a["start"] < b["end"] and b["start"] < a["end"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True, type=Path)
    ap.add_argument("--tasks", required=True, type=Path, help="the cc_tasks/ directory the source files are in")
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    a = ap.parse_args()
    since, until = ts(a.since), ts(a.until)
    events = []
    for line in a.store.read_text(encoding="utf-8").splitlines():
        if line.strip():
            e = json.loads(line)
            if e.get("timestamp") and since <= ts(e["timestamp"]) <= until:
                events.append(e)
    events.sort(key=lambda e: e["timestamp"])
    ivs = intervals(events, until)
    code = {iv["file"]: changes_code(a.tasks, iv["file"]) for iv in ivs}
    print(f"# SEL-179 sensors, {a.since} to {a.until}\n")
    print(f"Events read in the window: {len(events)}. Launch intervals: {len(ivs)}.\n")

    pairs = [(x, y) for i, x in enumerate(ivs) for y in ivs[i + 1:] if overlaps(x, y)]
    both = [(x, y) for x, y in pairs if code[x["file"]] and code[y["file"]]]
    print("## (a) Overlapping launch intervals of two tasks\n")
    print(f"- pairs: {len(pairs)}; both code-changing: {len(both)}; read-only tasks launched: "
          f"{sum(not v for v in code.values())}")
    for x, y in pairs:
        print(f"  - {Path(x['file']).name[:60]} | {Path(y['file']).name[:60]} | "
              f"both code-changing: {code[x['file']] and code[y['file']]}")

    print("\n## (b) Red gates\n")
    gates = [e for e in events if e.get("event_type") == "gate_run"
             and (e.get("payload") or {}).get("call_site") in GATE_SITES]
    reds = [e for e in gates if (e["payload"].get("outcome") or "") != "pass"]
    confined = [e for e in reds if e["payload"].get("failed_files")
                and set(e["payload"]["failed_files"]) <= LOAD_SENSITIVE]
    n = len(gates)
    rate = (lambda k: "n/a" if not n else f"{k}/{n} = {k / n:.1%}")
    print(f"- gates at {', '.join(GATE_SITES)}: {n}")
    print(f"- red, all: {rate(len(reds))}")
    print(f"- red, leaving out reds confined to the load-sensitive list: {rate(len(reds) - len(confined))}")
    print(f"- red, confined to the load-sensitive list: {len(confined)}")
    for e in reds:
        p = e["payload"]
        gt = ts(p.get("started_at") or e["timestamp"]), ts(p.get("ended_at") or e["timestamp"])
        beside = [iv for iv in ivs if iv["task"] != p.get("task_id") and iv["start"] < gt[1] and gt[0] < iv["end"]]
        load = (e in confined) and bool(beside)
        print(f"  - {e['timestamp'][:16]} {p.get('call_site')} {p.get('branch')} outcome={p.get('outcome')} "
              f"load1 {p.get('load1_start')}->{p.get('load1_end')} failed={p.get('failed_files')} "
              f"other lane running: {bool(beside)}; attributable to load: {load}")

    print("\n## (c) Merges refused for the other lane's change\n")
    blocked = [iv for iv in ivs if iv["outcome"] == "merge_blocked"]
    other = [iv for iv in blocked if any(overlaps(iv, o) and o["outcome"] == "merged" and o["end"] <= iv["end"]
                                         for o in ivs)]
    print(f"- merge_blocked finishes: {len(blocked)}; with another task merged during its interval: {len(other)}")
    for iv in blocked:
        print(f"  - {iv['end'].isoformat()[:16]} {Path(iv['file']).name[:70]} reason={iv['merge'].get('reason')} "
              f"other lane merged under it: {iv in other}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
