#!/usr/bin/env python3
"""DIAG-002 evidence: is a build in state `in_progress` during a `queue_not_moving` episode of a one-slot repository?

    python docs/evidence/diag002/probe_running.py --factory <factory checkout> --now 2026-12-03T04:22:00Z [--repo NAME]

For each episode of factory's own `queue_history` (imported, nothing written), read from the same record: every build
task (not a check-in) whose state was `in_progress` over the episode, by the task's own state events. Prints, per
repository, how many episodes and hours had a build running the whole time or part of it, against the slots the
episode was read with; and for the named repository the episodes over the point to look, one line each.
"""
import argparse
import re
import sys
from datetime import timedelta
from pathlib import Path


def running_spans(t, now):
    """[(from, to)] in which the task's state was in_progress, from its own state events."""
    out, start = [], None
    for at, st, *_ in sorted(t.states, key=lambda x: x[0]):
        if st == "in_progress" and start is None:
            start = at
        elif st != "in_progress" and start is not None:
            out.append((start, at))
            start = None
    if start is not None:
        out.append((start, now))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--factory", required=True)
    ap.add_argument("--now", required=True)
    ap.add_argument("--repo", default="")
    ap.add_argument("--look", type=float, default=0.633)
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
    ooda = re.compile(cfg["check_in_pattern"])
    print(f"check_in_pattern: {cfg['check_in_pattern']}")
    print("repo | slots | closed episodes | hours | episodes with builds in_progress >= slots for over half of it | their hours "
          "| of those over the point to look | their hours")
    for name, path in sorted(paths.items()):
        rec = si.read_repo(name, path, cfg, since, sessions, now)
        if (rec.unread and not rec.tasks) or not rec.dispatcher:
            continue
        spans = [(t, s0, s1) for t in rec.tasks.values() if not ooda.match(t.name or "")
                 for s0, s1 in running_spans(t, now)]
        eps = [e for e in si.queue_history(rec, cfg, since, now, sessions) if e["end"]]
        n = h = nl = hl = 0
        lines = []
        for e in eps:
            s, end = max(e["start"], since), e["end"]
            dur = (end - s).total_seconds()
            if dur <= 0:
                continue
            cover = []
            for t, s0, s1 in spans:
                ov = (min(end, s1) - max(s, s0)).total_seconds()
                if ov > 0:
                    cover.append((ov, t))
            # seconds with at least `slots` builds running is bounded above by the sum; for one slot it is the union
            tot = sum(ov for ov, _ in cover)
            full = tot / dur >= 0.5 * rec.max_parallel
            if full:
                n += 1
                h += e["hours"]
                if e["hours"] > a.look:
                    nl += 1
                    hl += e["hours"]
            if name == a.repo and e["hours"] > a.look:
                who = ", ".join(f"{t.code or t.id[:8]} {ov / dur:.0%}" for ov, t in sorted(cover, key=lambda x: -x[0])[:3])
                lines.append(f"  {si.iso(s)} to {si.iso(end)} {e['hours']:7.3f} h read {e.get('running')} of {e.get('slots')}"
                             f"; how: {e.get('how')}; ended_by: {e['ended_by']}; in_progress builds: {who or 'none'}")
        print(f"{name} | {rec.max_parallel} | {len(eps)} | {sum(e['hours'] for e in eps):.1f} | {n} | {h:.1f} | {nl} | {hl:.1f}")
        for line in lines:
            print(line)


if __name__ == "__main__":
    main()
