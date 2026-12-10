#!/usr/bin/env python3
"""SEL-163 step 4: replay the new reading over the recorded reds.

    PYTHONPATH=$(pwd -P) python docs/evidence/red_shared_with_main/tools/replay.py <repos root> <out.json> <repo> ...

Read only: it reads each repository's event store and runs `git diff` / `git merge-base` in its primary checkout; it
writes only `<out.json>`. Zero tokens.

Two populations, each tagged with the windows it falls in (`WINDOWS`: factory DIAG-001's 14 days to 2026-12-02T11:43Z,
and the SEL-157 after-action window 2026-12-01T00:00Z to 2026-12-06T07:00Z):

1. **Blocks.** Every `dispatch_finished` `merge_blocked` `regate_red`. For each: the failed files of the gate the block
   names (its `gate_run` record), what the branch changed (`git diff --name-only <base>...<commit>` of that record, else
   `<fork> <commit>`), and `gate_plan.red_class` over the records before the block, at the block's time, with a 24 h
   window and the R39 closure as it stood. For a block R42 re-gates (classed main's or unshared): the first later green
   reading
   (`gate_plan._green_reading`: a passing full gate, or a landed finish on one, of a commit holding the block's base
   and on main) and the next act on the task as recorded (a redrive, a launch, a finish, a state change out of
   `blocked`). Hours saved = next act minus the green reading, floored at 0; a task with no next act by `--until`
   counts to `--until`.
2. **N4 gates.** Every red whole-suite `gate_run` (the after-action report's N4 population): whether another task's red
   shares a failed file within 24 h either side (N4's definition), and whether the new reading classes it main's at its
   own time (another task's red BEFORE it, or a red run on its base, and a branch that changed no failed file).

Approximations, stated in the output: "on main" is read against each repository's main as it stands now, not at the
reading's time (a commit a merge fast-forwarded onto main was on main from that merge); a re-gate is assumed to run at
the green reading's time, as a pass would within its interval; whether that re-gate would have been green is not
known, so the eventual outcome of the task's next round is reported beside it.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from seldon.core import gate_plan as GP

WINDOWS = {"diag001": ("2026-11-18T11:43:00Z", "2026-12-02T11:43:00Z"),
           "after_action": ("2026-12-01T00:00:00Z", "2026-12-06T07:00:00Z")}
UNTIL = "2026-12-09T23:59:59Z"
WINDOW_S = 86400


def _ts(s: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def _windows(t: str) -> list:
    return [k for k, (a, b) in WINDOWS.items() if a <= t < b]


def store(root: Path) -> Path | None:
    for p in (root / ".git" / "seldon" / "events.jsonl", root / "seldon_events.jsonl"):
        if p.is_file():
            return p
    return None


def read(path: Path) -> list:
    out = []
    for line in path.open(encoding="utf-8", errors="replace"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict):
            e["timestamp"] = e.get("timestamp") or ""
            out.append(e)
    out.sort(key=lambda e: e["timestamp"])
    return out


def git(root: Path, *a) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)


def changed(root: Path, run: dict) -> list | None:
    """What the gated tree changed against main: base...commit, else fork..commit; None when git cannot say."""
    p = run.get("payload") or {}
    for a, b, sep in ((p.get("base"), p.get("commit"), "..."), (p.get("fork"), p.get("commit"), " ")):
        if a and b:
            r = git(root, "diff", "--name-only", f"{a}...{b}") if sep == "..." else git(root, "diff", "--name-only", a, b)
            if r.returncode == 0:
                return [x for x in r.stdout.splitlines() if x]
    return None


def next_act(events: list, i: int, task_id: str) -> dict | None:
    for e in events[i + 1:]:
        p = e.get("payload") or {}
        et = e.get("event_type")
        if et in ("dispatch_redrive", "dispatch_launched", "dispatch_finished", GP.EVENT_MAIN_RED_REGATED) \
                and p.get("task_id") == task_id:
            return {"at": e["timestamp"], "what": et + (f" by {p.get('by')}" if p.get("by") else "")}
        if et == "artifact_state_changed" and p.get("artifact_id") == task_id and p.get("to_state") != "blocked":
            return {"at": e["timestamp"], "what": f"state -> {p.get('to_state')} by {e.get('actor')}"}
    return None


def next_finish(events: list, i: int, task_id: str) -> str | None:
    for e in events[i + 1:]:
        p = e.get("payload") or {}
        if e.get("event_type") == "dispatch_finished" and p.get("task_id") == task_id:
            return p.get("outcome")
    return None


def names(events: list) -> dict:
    out = {}
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == "artifact_created" and p.get("artifact_type") == "ResearchTask":
            out[p.get("artifact_id")] = (p.get("properties") or {}).get("name") or p.get("name")
    return out


def replay(root: Path) -> dict:
    path = store(root)
    if path is None:
        return {"store": None}
    events = read(path)
    nm = names(events)
    runs = {e.get("event_id"): e for e in events if e.get("event_type") == GP.EVENT_GATE_RUN}
    main = (git(root, "rev-parse", "main").stdout.strip() or git(root, "rev-parse", "HEAD").stdout.strip())
    anc_cache: dict = {}

    def is_ancestor(a: str, b: str) -> bool:
        if (a, b) not in anc_cache:
            anc_cache[(a, b)] = git(root, "merge-base", "--is-ancestor", a, b).returncode == 0
        return anc_cache[(a, b)]

    blocks, gates = [], []
    for i, e in enumerate(events):
        p = e.get("payload") or {}
        t = e["timestamp"]
        if e.get("event_type") == "dispatch_finished" and p.get("outcome") == "merge_blocked" \
                and (p.get("merge") or {}).get("reason") == "regate_red" and _windows(t):
            merge = p["merge"]
            run = runs.get((merge.get("gate") or {}).get("gate_run"))
            row = {"task": nm.get(p.get("task_id")) or p.get("source_file"), "task_id": p.get("task_id"), "at": t,
                   "windows": _windows(t), "gate_run": (run or {}).get("event_id"), "next_finish":
                   next_finish(events, i, p.get("task_id"))}
            if run is None:
                row.update({"class": "no_gate_record", "why": "the block names no gate_run the store holds"})
                blocks.append(row)
                continue
            rp = run["payload"]
            writes = changed(root, run)
            before = events[:i]
            cls = GP.red_class(before, task_id=p.get("task_id"), failed_files=rp.get("failed_files"),
                               writes=writes or [], base=rp.get("base"), at=_ts(t), window_s=WINDOW_S,
                               closure=GP.main_red(before))
            row.update({"failed": rp.get("failed_files") or [], "writes_known": writes is not None,
                        "class": cls["class"], "why": cls["why"], "evidence": cls.get("evidence")})
            act = next_act(events, i, p.get("task_id"))
            row["next_act"] = act
            if cls["class"] in GP.R42_CLASSES and rp.get("base"):
                green = next((g for g in events[i + 1:]
                              if GP._green_reading(g, _ts(t), rp["base"], is_ancestor, main)), None)
                row["green"] = green and {"at": green["timestamp"], "event": green.get("event_type"),
                                          "id": green.get("event_id")}
                if green:
                    end = _ts((act or {}).get("at") or UNTIL)
                    row["waited_h"] = round((end - _ts(t)).total_seconds() / 3600, 2)
                    row["saved_h"] = round(max(0.0, (end - _ts(green["timestamp"])).total_seconds() / 3600), 2)
            blocks.append(row)
        if e.get("event_type") == GP.EVENT_GATE_RUN and p.get("tier") == "full" and p.get("outcome") != "pass" \
                and _windows(t):
            gates.append((i, e))
    reds = [e for e in runs.values() if (e.get("payload") or {}).get("tier") == "full"
            and (e.get("payload") or {}).get("outcome") != "pass"]
    gate_rows = []
    for i, e in gates:
        p = e["payload"]
        ff = set(p.get("failed_files") or [])
        n4 = any(o is not e and (o["payload"].get("task_id") != p.get("task_id"))
                 and abs((_ts(o["timestamp"]) - _ts(e["timestamp"])).total_seconds()) <= WINDOW_S
                 and ff & set(o["payload"].get("failed_files") or []) for o in reds)
        writes = changed(root, e) if ff else []
        before = events[:i]
        cls = GP.red_class(before, task_id=p.get("task_id"), failed_files=sorted(ff), writes=writes or [],
                           base=p.get("base"), at=_ts(e["timestamp"]), window_s=WINDOW_S, closure=GP.main_red(before))
        gate_rows.append({"id": e.get("event_id"), "at": e["timestamp"], "windows": _windows(e["timestamp"]),
                          "task": nm.get(p.get("task_id")), "call_site": p.get("call_site"), "n4_shared": n4,
                          "class": cls["class"], "writes_known": writes is not None,
                          "failed": sorted(ff)})
    full_gates = {k: sum(1 for e in runs.values() if (e.get("payload") or {}).get("tier") == "full"
                         and k in _windows(e["timestamp"])) for k in WINDOWS}
    return {"store": str(path), "main": main, "blocks": blocks, "gates": gate_rows, "full_gates": full_gates}


def main(argv) -> int:
    if len(argv) < 4:
        print(__doc__, file=sys.stderr)
        return 2
    root, out, repos = Path(argv[1]), Path(argv[2]), argv[3:]
    res = {"windows": WINDOWS, "until": UNTIL, "window_s": WINDOW_S,
           "ran_at": datetime.now(timezone.utc).isoformat(), "repos": {r: replay(root / r) for r in repos}}
    out.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    for r, v in res["repos"].items():
        b = v.get("blocks") or []
        print(f"{r}: store={v.get('store')} blocks={len(b)} main={sum(1 for x in b if x.get('class') == 'main')} "
              f"red_full_gates={len(v.get('gates') or [])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
