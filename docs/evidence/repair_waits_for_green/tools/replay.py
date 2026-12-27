#!/usr/bin/env python3
"""SEL-339 step 1: every `regate_red` block classed `main`, `unshared` or `flake` since 2026-12-10 in four stores.

    PYTHONPATH=$(pwd -P) python docs/evidence/repair_waits_for_green/tools/replay.py <repos root> [<until>]

Read only and zero tokens: it reads each repository's event store, the gates' per-test rows under its `logs/`, and runs
`git merge-base --is-ancestor` in its primary checkout. It prints markdown tables. Per block:

- what main was recorded red on at the block's time (`gate_plan.main_reds`), and the event that says so;
- of those files, the ones the branch's own gate ran and passed (`gate_plan.files_passed`), or `not shown`;
- whether Amendment 63.1 would have re-gated it at the next pass (`gate_plan.repairs`);
- the re-gate by code (`dispatch_main_red_regated`), its green reading's call site, and the hours from the block;
- a hand's redrive of that block, if one came before any re-gate by code.

"On main" is read against main as it stands now, as SEL-163's replay read it."""
from __future__ import annotations

import statistics
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from seldon.core import gate_plan as GP
from seldon.core.events import read_events

REPOS = ("seldon", "factory", "squiddy", "critical-thinking-ai")
SINCE = "2026-12-10"
#: SEL-293 merged: from here merge gates are bounded, and only main's scheduled run is a full pass.
BOUNDED_FROM = "2026-12-24T22:30:00Z"


def at(e: dict) -> datetime:
    return datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))


def hours(a: dict, b: dict | None) -> str:
    return "" if b is None else f"{(at(b) - at(a)).total_seconds() / 3600:.1f}"


def short(files) -> str:
    fs = sorted("(no file named)" if f is None else Path(f).name for f in files)
    return ", ".join(f"`{f}`" for f in fs[:2]) + (f" and {len(fs) - 2} more" if len(fs) > 2 else "")


def read(root: Path, until: str) -> list:
    events = [e for e in read_events(root) if (e.get("timestamp") or "") <= until]
    main = subprocess.run(["git", "-C", str(root), "rev-parse", "main"], capture_output=True, text=True,
                          check=True).stdout.strip()
    seen, ran = {}, {}

    def anc(a, b):
        if (a, b) not in seen:
            seen[a, b] = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", a, b],
                                        capture_output=True).returncode == 0
        return seen[a, b]

    def passed(run):
        return ran.setdefault(run["event_id"], GP.files_passed(run, root))

    rows = []
    for i, e in enumerate(events):
        p = e.get("payload") or {}
        merge = p.get("merge") or {}
        cls = (merge.get("red_class") or {}).get("class")
        if ((e.get("timestamp") or "") < SINCE or e["event_type"] != "dispatch_finished"
                or merge.get("reason") != "regate_red" or cls not in GP.R42_CLASSES):
            continue
        tid, before, after = p["task_id"], events[:i + 1], events[i + 1:]
        # The closure is asked at the block's time, so the reds are read from the records up to it.
        reds = GP.main_reds(before, is_ancestor=anc, main=main, passed=passed)
        gate = next(x for x in before if x["event_id"] == merge["gate"]["gate_run"])
        rows_read = bool(passed(gate)) or bool((gate["payload"].get("per_test") or {}).get("status") == "recorded")
        end = next((k for k, x in enumerate(after) if x["event_type"] == "dispatch_finished"
                    and x["payload"].get("task_id") == tid), len(after))
        mine = [x for x in after[:end + 1] if (x.get("payload") or {}).get("task_id") == tid]
        regate = next((x for x in mine if x["event_type"] == GP.EVENT_MAIN_RED_REGATED), None)
        redrive = next((x for x in mine if x["event_type"] == "dispatch_redrive"), None)
        nxt = next((x for x in mine if x["event_type"] == "dispatch_finished"), None)
        green = next((x for x in events if regate and x["event_id"] == regate["payload"].get("green")), None)
        gp = (green or {}).get("payload") or {}
        rows.append({
            "e": e, "tid": tid, "cls": cls, "failed": merge["gate"].get("failed_files") or [], "reds": reds,
            "ran": sorted(set(reds) & passed(gate) - {None}) if rows_read else None,
            "repairs": GP.repairs(before, e, is_ancestor=anc, main=main, passed=passed),
            "regate": regate, "green": gp.get("call_site") or ("landing" if green else ""), "redrive": redrive,
            "outcome": (nxt or {}).get("payload", {}).get("outcome", "none"), "bounded": e["timestamp"] >= BOUNDED_FROM})
    return rows


def median(xs: list) -> str:
    return f"{statistics.median(xs):.1f}" if xs else "none"


def main(argv: list) -> int:
    root, until = Path(argv[0]), argv[1] if len(argv) > 1 else "9999"
    every = []
    for repo in REPOS:
        rows = read(root / repo, until)
        every += rows
        print(f"\n### {repo}\n")
        print("| block | task | class | failed in its gate | main was red on (record) | its gate ran and passed | "
              "63.1 re-gates it | re-gate by code, h (green) | hand redrive, h | next finish |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            reds = "; ".join(f"{short([f])} ({v[-1]['event_id'][:8]})" for f, v in r["reds"].items())
            ran = "not shown" if r["ran"] is None else (short(r["ran"]) if r["ran"] else "none of them")
            print(f"| {r['e']['timestamp'][5:16]}Z `{r['e']['event_id'][:8]}` | `{r['tid'][:8]}` | {r['cls']} | "
                  f"{short(r['failed'])} | {reds or 'nothing'} | {ran if r['reds'] else ''} | "
                  f"{'**yes**' if r['repairs'] else 'no'} | "
                  f"{hours(r['e'], r['regate'])} {'(' + r['green'] + ')' if r['green'] else ''} | "
                  f"{hours(r['e'], r['redrive'])} | {r['outcome']} |")
    print("\n### Counts\n")
    for label, rows in (("whole gates", [r for r in every if not r["bounded"]]),
                        ("bounded gates", [r for r in every if r["bounded"]])):
        waits = [(at(r["regate"]) - at(r["e"])).total_seconds() / 3600 for r in rows if r["regate"]]
        print(f"- {label}: {len(rows)} blocks {dict(Counter(r['cls'] for r in rows))}; re-gated by code {len(waits)}, "
              f"median wait {median(waits)} h; hand redrives before any re-gate "
              f"{sum(bool(r['redrive']) and not r['regate'] for r in rows)}")
    for cls in GP.R42_CLASSES:
        got = Counter(r["outcome"] for r in every if r["regate"] and r["cls"] == cls)
        print(f"- `{cls}` blocks re-gated by code, by next finish: {dict(got)}")
    print(f"- blocks Amendment 63.1 re-gates with no green main: {sum(bool(r['repairs']) for r in every)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
