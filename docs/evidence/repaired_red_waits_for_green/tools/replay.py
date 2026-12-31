#!/usr/bin/env python3
"""SEL-390 step 4: when each `regate_red` block would be re-gated by code, before and after Amendment 71.1.

    PYTHONPATH=$(pwd -P) python docs/evidence/repaired_red_waits_for_green/tools/replay.py <repos root> <until>

`<until>` is an ISO time in UTC (`2026-12-31T02:20:00Z`). Read only and zero tokens: it reads each repository's event
store, the gates' per-test rows under its `logs/`, and runs `git merge-base --is-ancestor` in its primary checkout. It
prints markdown tables. Per block that recorded a class R42 re-gates:

- the first moment `gate_plan.r42_due` is due with the records up to it, and by what: `green`, `repairs` or `answered`;
- the same with Amendment 71.1 taken out (`reds_answered` answering nothing), which is the rule as it stood;
- what happened: the re-gate by code, a hand's redrive, the task's next finish.

A task's one re-gate is left out of the first two, so a second block of one task is still read. "On main" is read against
main as it stands now, as the replays of ADDENDA 38 and 63 read it. The repositories are read side by side."""
from __future__ import annotations

import statistics
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

from seldon.core import gate_plan as GP
from seldon.core.events import read_events

REPOS = ("seldon", "factory", "squiddy", "arnold", "critical-thinking-ai")
#: SEL-293 merged: from here merge gates are bounded, and only main's scheduled run is a full pass.
BOUNDED_FROM = "2026-12-24T22:30:00Z"


def at(e: dict) -> datetime:
    return datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))


def hours(a: dict, b: dict | None) -> str:
    return "" if b is None else f"{(at(b) - at(a)).total_seconds() / 3600:.1f}"


def names(files) -> str:
    fs = sorted("(no file named)" if f is None else Path(f).name for f in files)
    return ", ".join(f"`{f}`" for f in fs[:2]) + (f" and {len(fs) - 2} more" if len(fs) > 2 else "")


def first_due(events: list, i: int, tid: str, ask, new: bool) -> tuple:
    """`(event, reading)` at which `tid`'s block `events[i]` first falls due, before the task's next launch or finish."""
    whole = GP.reds_answered
    GP.reds_answered = whole if new else (lambda *a, **k: {})
    try:
        for k in range(i, len(events)):
            e = events[k]
            p = e.get("payload") or {}
            if k > i and e["event_type"] == "dispatch_finished" and p.get("task_id") == tid:
                break
            if k > i and e["event_type"] not in (GP.EVENT_GATE_RUN, "dispatch_finished"):
                continue
            seen = [x for x in events[:k + 1] if x["event_type"] != GP.EVENT_MAIN_RED_REGATED]
            got = GP.r42_due(seen, tid, **ask)
            if got["due"]:
                return e, got
        return None, None
    finally:
        GP.reds_answered = whole


def read(args: tuple) -> list:
    root, until = args
    kinds = (GP.EVENT_GATE_RUN, "dispatch_finished", "dispatch_redrive", GP.EVENT_MAIN_RED_REGATED)
    events = [e for e in read_events(root) if "" < (e.get("timestamp") or "") <= until and e["event_type"] in kinds]
    main = subprocess.run(["git", "-C", str(root), "rev-parse", "main"], capture_output=True, text=True,
                          check=True).stdout.strip()
    seen, ran = {}, {}

    def anc(a, b):
        if (a, b) not in seen:
            seen[a, b] = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", a, b],
                                        capture_output=True).returncode == 0
        return seen[a, b]

    def passed(run):
        if run["event_id"] not in ran:
            ran[run["event_id"]] = GP.files_passed(run, root)
        return ran[run["event_id"]]

    ask = {"is_ancestor": anc, "main": main, "passed": passed}
    rows = []
    for i, e in enumerate(events):
        p = e.get("payload") or {}
        merge = p.get("merge") or {}
        cls = (merge.get("red_class") or {}).get("class")
        if e["event_type"] != "dispatch_finished" or merge.get("reason") != "regate_red" or cls not in GP.R42_CLASSES:
            continue
        tid = p["task_id"]
        after = [x for x in events[i + 1:] if (x.get("payload") or {}).get("task_id") == tid]
        end = next((k for k, x in enumerate(after) if x["event_type"] == "dispatch_finished"), len(after))
        mine = after[:end + 1]
        nxt = mine[-1]["payload"].get("outcome") if mine and mine[-1]["event_type"] == "dispatch_finished" else "none"
        old, _ = first_due(events, i, tid, ask, new=False)
        new, got = first_due(events, i, tid, ask, new=True)
        rows.append({
            "repo": root.name, "e": e, "cls": cls, "failed": (merge.get("gate") or {}).get("failed_files") or [],
            "task": Path(p.get("source_file") or tid).stem.split("_")[1] if p.get("source_file") else tid[:8],
            "old": old, "new": new, "by": "" if got is None else next(
                (k for k in ("answered", "repairs") if got.get(k)), "green"), "answered": (got or {}).get("answered"),
            "regate": next((x for x in mine if x["event_type"] == GP.EVENT_MAIN_RED_REGATED), None),
            "redrive": next((x for x in mine if x["event_type"] == "dispatch_redrive"), None), "next": nxt})
    return rows


def median(xs: list) -> str:
    return f"{statistics.median(xs):.1f}" if xs else "none"


def main(argv: list) -> int:
    root, until = Path(argv[0]), argv[1]
    with ProcessPoolExecutor(len(REPOS)) as pool:
        by_repo = list(pool.map(read, [(root / r, until) for r in REPOS]))
    every = [r for rows in by_repo for r in rows]
    for repo, rows in zip(REPOS, by_repo):
        print(f"\n### {repo}: {len(rows)} blocks\n")
        if not rows:
            continue
        print("| block | task | class | failed in its gate | due before, h | due now, h | by | sooner by, min | "
              "re-gated by code, h | hand redrive, h | next finish |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            sooner = ("" if r["new"] is None or r["new"] is r["old"] else "not due before" if r["old"] is None
                      else f"{(at(r['old']) - at(r['new'])).total_seconds() / 60:.1f}")
            print(f"| {r['e']['timestamp'][5:16]}Z `{r['e']['event_id'][:8]}` | {r['task']} | {r['cls']} | "
                  f"{names(r['failed'])} | {hours(r['e'], r['old']) or 'never'} | {hours(r['e'], r['new']) or 'never'} | "
                  f"{r['by']} | {sooner} | {hours(r['e'], r['regate'])} | "
                  f"{hours(r['e'], r['redrive'])} | {r['next']} |")
    print("\n### What answered each file, for the blocks that fall due sooner\n")
    for r in every:
        if r["answered"]:
            print(f"- {r['repo']} {r['task']} (`{r['e']['event_id'][:8]}`), due {r['new']['timestamp'][5:16]}Z: "
                  + ", ".join(f"`{Path(f).name}` by `{eid[:8]}`" for f, eid in r["answered"].items()))
    print("\n### Counts\n")
    for label, rows in (("whole gates", [r for r in every if r["e"]["timestamp"] < BOUNDED_FROM]),
                        ("bounded gates", [r for r in every if r["e"]["timestamp"] >= BOUNDED_FROM])):
        rows = [r for r in rows if r["cls"] == GP.RED_MAIN]
        waits = {k: [float(hours(r["e"], r[k])) for r in rows if r[k]] for k in ("regate", "old", "new")}
        print(f"- {label}, class main: {len(rows)} blocks; re-gated by code {len(waits['regate'])}, median "
              f"{median(waits['regate'])} h; due before {len(waits['old'])}, median {median(waits['old'])} h; due now "
              f"{len(waits['new'])}, median {median(waits['new'])} h; red again after a re-gate by code "
              f"{sum(bool(r['regate']) and r['next'] == 'merge_blocked' for r in rows)}")
    other = [r for r in every if r["cls"] != GP.RED_MAIN]
    moved = sum((r["old"] or {}).get("event_id") != (r["new"] or {}).get("event_id") for r in other)
    print(f"- flake and unshared: {len(other)} blocks; moved by the change {moved}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
