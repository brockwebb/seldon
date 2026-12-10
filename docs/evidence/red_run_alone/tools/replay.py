#!/usr/bin/env python3
"""SEL-214 step 4: run each seldon `regate_red` block's failed files alone, at the commit its red gate ran on and at
the base it recorded, twice, and write the class each pair gives beside the class `red_class` gave.

    PYTHONPATH=$(pwd -P) python docs/evidence/red_run_alone/tools/replay.py <store checkout> <out dir> \
        [--since 2026-12-01T00:00:00Z] [--limit N] [--timeout-s 600] [--tries 2] [--wall-s 5400]

Checkpointed (~/GitHub/CLAUDE.md section 15): the unit is one block, keyed `<store line>:<gate_run id>`; each finished
block is appended to `<out dir>/replay.jsonl` and flushed and fsynced before the next starts; a re-run skips every key
the file holds (the re-run IS the resume). `--limit` is the pilot (3). Ceilings: `--wall-s` of wall time (90 min) and
3 consecutive blocks whose tip or base git no longer holds; either stops before the next block and exits 3 naming it.
Progress goes to stdout after every block (done/total, seconds, ETA).

Read-only on the store: it reads `<store checkout>`'s events, writes no record (`alone_pair(record=None)`), and makes
and removes its own throwaway checkouts (`gate_plan.run_alone`), with the checkout this runs in as the git repository.
The test command is seldon's `dispatch.gate.test_command`, as `dispatch.gate.red_alone` would default to it.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import worktree as WT
from seldon.core.events import read_events

MISSING_CEILING = 3


def _blocks(events: list, since: str) -> list:
    """Every `merge_blocked` `regate_red` finish at or after `since`, with its gate record, oldest first."""
    by_id = {e.get("event_id"): (i, e) for i, e in enumerate(events) if e.get("event_type") == GP.EVENT_GATE_RUN}
    out = []
    for i, e in enumerate(events):
        p = e.get("payload") or {}
        m = p.get("merge") or {}
        if (e.get("event_type") != D.EVENT_FINISHED or p.get("outcome") != "merge_blocked"
                or m.get("reason") != "regate_red" or str(e.get("timestamp")) < since):
            continue
        gid = (m.get("gate") or {}).get("gate_run")
        rec = (by_id.get(gid) or (None, None))[1]
        q = (rec or {}).get("payload") or {}
        out.append({"key": f"{i}:{gid}", "line": i + 1, "at": e.get("timestamp"), "task_id": p.get("task_id"),
                    "source_file": p.get("source_file"), "gate_run": gid, "commit": q.get("commit"),
                    "base": m.get("base") or q.get("base"),
                    "failed_files": list(q.get("failed_files") or (m.get("gate") or {}).get("failed_files") or []),
                    "gate_seconds": q.get("wall_seconds") or q.get("seconds"), "gate_outcome": q.get("outcome"),
                    "red_class_recorded": (m.get("red_class") or {}).get("class")})
    return out


def _held(repo: Path, sha: str | None) -> bool:
    return bool(sha) and WT.git(repo, "cat-file", "-e", f"{sha}^{{commit}}").returncode == 0


def _done(path: Path) -> set:
    if not path.is_file():
        return set()
    return {json.loads(line)["key"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def _append(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _records_class(events: list, b: dict, at_index: int) -> dict:
    """`red_class` over the records before the block, at its time, with what the branch changed (as SEL-163's replay)."""
    repo = Path.cwd()
    writes = []
    if b["commit"] and b["base"]:
        r = WT.git(repo, "diff", "--name-only", f"{b['base']}...{b['commit']}")
        writes = r.stdout.split() if r.returncode == 0 else []
    at = datetime.fromisoformat(str(b["at"]).replace("Z", "+00:00"))
    return GP.red_class(events[:at_index], task_id=b["task_id"], failed_files=b["failed_files"], writes=writes,
                        base=b["base"], at=at, window_s=86400)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("store")
    ap.add_argument("out")
    ap.add_argument("--since", default="2026-12-01T00:00:00Z")
    ap.add_argument("--limit", type=int, default=None, help="the pilot: stop after this many new blocks")
    ap.add_argument("--timeout-s", type=float, default=600.0)
    ap.add_argument("--tries", type=int, default=2)
    ap.add_argument("--wall-s", type=float, default=5400.0)
    ap.add_argument("--newest-first", action="store_true",
                    help="run the remaining blocks newest first (a resume under a wall ceiling that may not cover all)")
    ap.add_argument("--log", default="/tmp/sel214_replay_runs/replay_runs.log",
                    help="the runs' output and the recorder's per-test files (absolute: each run's cwd is its checkout)")
    a = ap.parse_args()
    repo = Path.cwd().resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    ckpt = out / "replay.jsonl"
    config = yaml.safe_load((repo / "seldon.yaml").read_text(encoding="utf-8"))
    cfg = D.load_dispatch_config(repo, config)
    gcfg = cfg[GP.CONFIG_KEY]
    ra = GP.load_red_alone({"timeout_s": a.timeout_s}, gcfg["test_command"])
    events = read_events(Path(a.store))
    blocks = _blocks(events, a.since)
    done = _done(ckpt)
    todo = [b for b in blocks if b["key"] not in done]
    if a.newest_first:
        todo.reverse()
    print(f"replay: {len(blocks)} block(s) since {a.since}; {len(done)} in the checkpoint; {len(todo)} to run; "
          f"ceiling {a.timeout_s:g} s per run, {a.tries} tries, wall {a.wall_s:g} s", flush=True)
    t0, ran, missing = time.monotonic(), 0, 0
    log = Path(a.log).resolve()
    log.parent.mkdir(parents=True, exist_ok=True)
    for b in todo:
        if a.limit is not None and ran >= a.limit:
            print(f"replay: pilot limit {a.limit} reached", flush=True)
            break
        if time.monotonic() - t0 > a.wall_s:
            print(f"replay: ABORT wall ceiling {a.wall_s:g} s", flush=True)
            return 3
        idx = int(b["key"].split(":")[0])
        row = {**b, "records": _records_class(events, b, idx)}
        row["records_class"] = row["records"]["class"]
        if not b["failed_files"]:
            row["skipped"] = "the red gate named no failed file: nothing runs (unclassed)"
        elif not (_held(repo, b["commit"]) and _held(repo, b["base"])):
            row["skipped"] = "git holds neither the tip nor the base" if not _held(repo, b["commit"]) else \
                "git does not hold the base"
            missing += 1
        else:
            missing = 0
            row["tries"] = []
            for n in range(a.tries):
                pair = GP.alone_pair(repo, tip=b["commit"], base=b["base"], files=b["failed_files"], ra=ra, gcfg=gcfg,
                                     log_path=log, links=list(cfg.get("worktree_links") or []))
                ac = GP.alone_class(b["failed_files"], tip=pair["tip"], base=pair["base"],
                                    absent_on_base=pair["absent_on_base"])
                row["tries"].append({"pair": pair, "class": (ac or {}).get("class"), "per_file": (ac or {}).get("per_file"),
                                     "seconds": pair["seconds"]})
        _append(ckpt, row)
        ran += 1
        el = time.monotonic() - t0
        print(f"replay: {len(done) + ran}/{len(blocks)} {b['source_file']} -> "
              f"{[t['class'] for t in row.get('tries', [])] or row.get('skipped')} "
              f"(records {row['records_class']}); {el:.0f} s elapsed, "
              f"ETA {el / ran * (len(todo) - ran):.0f} s", flush=True)
        if missing >= MISSING_CEILING:
            print(f"replay: ABORT {MISSING_CEILING} consecutive blocks whose commits git no longer holds", flush=True)
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
