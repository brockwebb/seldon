#!/usr/bin/env python3
"""DIAG-002 evidence: in the episodes where the dispatcher read "nothing eligible", what did the count take as waiting?

    python docs/evidence/diag002/probe_no_candidate.py --factory <factory checkout> --now 2026-12-03T04:22:00Z \
        --episodes docs/evidence/diag002/episodes_attributed.csv

For every closed episode classed C in `episodes_attributed.csv` (the pass in force for most of it printed `nothing
eligible`), and each task the count lists as waiting in it: when the task was created, when its `source_file` was first
written to the event store, and what the dispatcher's passes inside the episode printed for it. A task whose file was
registered after the episode began, or that the passes refused as not a candidate, was not launchable work then.
Reads factory's `silent_intervals.py` readers and each repository's event store; writes nothing.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from datetime import timedelta
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--factory", required=True)
    ap.add_argument("--now", required=True)
    ap.add_argument("--episodes", required=True)
    ap.add_argument("--look", type=float, default=0.633)
    ap.add_argument("--show", type=int, default=12)
    a = ap.parse_args()
    root = Path(a.factory)
    sys.path.insert(0, str(root / "scripts"))
    import silent_intervals as si

    cfg = si.load_config(si.CONFIG_DEFAULT)
    si.ACTORS = dict(cfg["actors"])
    si.set_resolve(cfg)
    now = si.ts(a.now)
    since = now - timedelta(days=14)
    base = (root / cfg["repos_root"]).resolve()
    paths = {}
    for name, _ in si.pp.read_registry(root / cfg["registry"]):
        p = root if name == cfg["self_name"] else base / name
        if p.is_dir():
            paths[name] = p
    sessions = si.read_sessions(paths, cfg)
    table = si.outcome_table(cfg)
    eps = [r for r in csv.DictReader(open(a.episodes)) if r["what_it_was"].startswith("C.")]
    tally = Counter()
    hours = Counter()
    shown = 0
    for name in sorted({r["repo"] for r in eps}):
        rec = si.read_repo(name, paths[name], cfg, since, sessions, now)
        si.read_passes(rec, cfg["pass_logs"].get(name, []), since, now, table)
        # when each task's source_file first appears in the store
        first_file = {}
        log = si.pp.event_log_of(paths[name], cfg["event_log_default"])
        with log.open(errors="replace") as fh:
            for raw in fh:
                try:
                    e = json.loads(raw)
                except ValueError:
                    continue
                p = e.get("payload") or {}
                props = p.get("properties") or {}
                tid = p.get("artifact_id")
                if tid and props.get("source_file") and e.get("event_type") in ("artifact_created", "artifact_updated"):
                    at = si.ts(e.get("timestamp"))
                    if at and (tid not in first_file or at < first_file[tid]):
                        first_file[tid] = at
        by_code = {}
        for t in rec.tasks.values():
            by_code.setdefault(t.code or t.id[:8], []).append(t)
        for r in [x for x in eps if x["repo"] == name]:
            s, end = si.ts(r["start"]), si.ts(r["end"])
            inside = [p for p in rec.passes if s <= p.at < end]
            reasons_of = {}
            for p in inside:
                for id8, reason, on in p.lines:
                    reasons_of.setdefault(id8, Counter())[reason + (" (waits)" if on else "")] += 1
            verdicts = []
            for code in [c.strip() for c in r["waiting"].split(",") if c.strip()]:
                for t in by_code.get(code, []):
                    ff = first_file.get(t.id)
                    seen = reasons_of.get(t.id[:8])
                    if ff is None or ff > s + timedelta(seconds=60):
                        v = "file registered after the episode began" if ff else "no source_file event found"
                    elif seen:
                        v = "passes printed: " + "+".join(sorted(seen))
                    else:
                        v = "no pass line names it"
                    verdicts.append((code, v, ff))
            kinds = Counter(v for _, v, _ in verdicts)
            if not verdicts:
                key = "no waiting task resolved"
            elif all(v.startswith("file registered after") for _, v, _ in verdicts):
                key = "every waiting task's file was registered after the episode began"
            elif all(v.startswith(("file registered after", "passes printed", "no source_file")) for _, v, _ in verdicts):
                key = "each waiting task was either unregistered then or refused by the passes as not a candidate"
            else:
                key = "at least one waiting task has no pass line in the episode"
            tally[key] += 1
            hours[key] += float(r["hours"])
            if float(r["hours"]) > a.look and shown < a.show:
                shown += 1
                print(f"{name} {r['start']} to {r['end']} {r['hours']} h ended_by {r['ended_by']}; {len(inside)} passes")
                for code, v, ff in verdicts[:6]:
                    print(f"    {code}: {v}" + (f" (file first in the store {si.iso(ff)})" if ff else ""))
    print("\n| what the waiting tasks were | episodes | hours |\n|---|---|---|")
    for k, n in tally.most_common():
        print(f"| {k} | {n} | {hours[k]:.1f} |")


if __name__ == "__main__":
    main()
