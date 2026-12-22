"""DIAG-013: the two readings behind factory's raise of 2026-12-22T04:04:40Z, each as it is and with one stand-in.

Read-only. Factory's event store is cut at --at (a temporary copy), as seldon DIAG-012's replay does; factory's own
code makes every reading. Each stand-in lives in this process only: it shows what the reading would have been, it is
not the fix.

    /opt/anaconda3/bin/python docs/evidence/diag013/tools/replay.py --at 2026-12-22T04:04:40Z --since 2026-12-18T06:14:43Z

Reading 1, the queue (`age_watch.queue_reading`): as it is; then with every task that an open `premise_false` Issue
holds (its newest `premise_false` refusal in the cut store names an Issue and no launch follows it: seldon's own rule,
`commands/dispatch_stations.premise_holds`, read here from the store without the graph) held off as a dated wait is.

Reading 2, the repeat count (`age_watch.family_events`): as it is; then with the history's spans of the category
--leave-out (default: an idle slot whose pass was classed `premise_waiting`) left out.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import age_watch as aw  # noqa: E402
import coordinator_tick as ct  # noqa: E402
import plan_page as pp  # noqa: E402
import silent_intervals as si  # noqa: E402

REPO = "factory"
FAMILY_KIND = "queue_not_moving"
LEAVE_OUT_DEFAULT = "idle_slot:premise_waiting"


def cut_store(at: datetime) -> Path:
    """Factory's event store up to `at`, in a temporary file."""
    out = Path(tempfile.mkdtemp(prefix="diag013_")) / "events.jsonl"
    with (FACTORY / ".git/seldon/events.jsonl").open() as src, out.open("w") as dst:
        for line in src:
            try:
                when = aw.ts(json.loads(line)["timestamp"])
            except (ValueError, KeyError):
                continue
            if when is not None and when <= at:
                dst.write(line)
    return out


def issue_holds(store: Path) -> dict:
    """task id -> the Issue of its newest `premise_false` refusal, when no launch follows that refusal."""
    last: dict = {}
    for line in store.open():
        ev = json.loads(line)
        p = ev.get("payload") or {}
        tid = p.get("task_id")
        if ev.get("event_type") == "dispatch_refused" and p.get("reason") == "premise_false" and tid:
            last[tid] = p.get("issue_id") or ""
        elif ev.get("event_type") == "dispatch_launched" and tid:
            last.pop(tid, None)
    return {t: i for t, i in last.items() if i}


def queue(board, at: datetime, acfg: dict, si_cfg: dict, check_in: str, extra: dict) -> None:
    """Print the watch's reading of factory's queue at `at`, with `extra` ((repo, task id) -> words) held off too."""
    qcfg, notes = si_cfg["queue"], []
    waits = aw.premise_waits(board, at, qcfg, check_in, notes=notes)
    held = {k: f"its premise waits until {v['until']}" for k, v in waits.items()}
    held.update(extra)
    # the pass lease is read live, so a gate running now would answer for `at`: the gate reading is left out
    real_gate, aw.gate_in_flight = aw.gate_in_flight, lambda *a, **k: ""
    try:
        q, slots, why = aw.queue_reading(board, REPO, qcfg, check_in, held, {}, unread=notes,
                                         gate_names=acfg["pass_gate_names"], now=at)
    finally:
        aw.gate_in_flight = real_gate
    if q is None:
        print(f"   queue: no waiting work read ({why or 'nothing waits with a slot free'}): no episode, no raise")
        return
    age = (at - q["start"]).total_seconds() / 3600
    print(f"   waiting: {[(w.code, w.refusal) for w in q['waiting']]}")
    print(f"   held:    {[(h.code, h.held_off) for h in q['held'] if h.candidate]}")
    print(f"   start {si.iso(q['start'])}, age {age:.3f} h ({age * 3600:.0f} s)")


def repeats(points: dict, raised: dict, acfg: dict, at: datetime, since: datetime, start: str) -> None:
    """Print the watch's count of earlier events of factory's waiting-queue family, and whether it diagnoses."""
    e = {"category": FAMILY_KIND, "kind": FAMILY_KIND, "repo": REPO, "start": start}
    window = at - timedelta(days=float(acfg["repeat_window_days"]))
    n = aw.family_events(points, raised, e, acfg, window, since)
    need = int(acfg["repeat_count"])
    print(f"   earlier events {n}; this is the {aw.ordinal(n + 1)}; repeat_count {need}; "
          f"{'a diagnosis is filed' if n + 1 >= need else 'no diagnosis: the check-in alone reads it'}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--at", required=True, help="the moment to read (ISO, UTC)")
    ap.add_argument("--since", required=True, help="where the raise counted its repeats from (ISO, UTC)")
    ap.add_argument("--leave-out", default=LEAVE_OUT_DEFAULT, help="the history category reading 2 leaves out")
    args = ap.parse_args()
    at, since = aw.ts(args.at), aw.ts(args.since)
    cfg = ct.load_config(FACTORY / "scripts/coordinator_tick.yaml")
    acfg = aw.load_config(FACTORY / cfg["age_watch"]["config"])
    si_cfg = si.load_config(FACTORY / acfg["silent_intervals_config"])
    cut, real_log = cut_store(at), pp.event_log_of
    pp.event_log_of = lambda path, default: cut if Path(path) == FACTORY else real_log(path, default)
    board = ct.read_board(FACTORY, cfg, at, FACTORY.parent)
    check_in = cfg["ooda_name_pattern"]
    print(f"factory at {si.iso(at)}; event store cut at that moment; code from {FACTORY}")

    print("\nReading 1, the queue, as it is:")
    queue(board, at, acfg, si_cfg, check_in, {})
    holds = issue_holds(cut)
    open_now = {t: i for t, i in holds.items()
                if (task := board.repos[REPO].tasks.get(t)) is not None and task.state in si_cfg["queue"]["waiting_states"]}
    names = {t: (board.repos[REPO].tasks[t].code or t[:8]) for t in open_now}
    print(f"Reading 1 with a task held by its open premise_false Issue held off "
          f"({', '.join(f'{names[t]} by Issue {i[:8]}' for t, i in open_now.items()) or 'none found'}):")
    queue(board, at, acfg, si_cfg, check_in,
          {(REPO, t): f"held by its open premise_false Issue {i[:8]} (seldon c13)" for t, i in open_now.items()})

    points = json.loads((FACTORY / "state/age_watch.json").read_text())
    raised = (json.loads((FACTORY / "state/tick.json").read_text()).get("age_watch") or {}).get("raised") or {}
    q_start = None
    waits = aw.premise_waits(board, at, si_cfg["queue"], check_in, notes=[])
    real_gate, aw.gate_in_flight = aw.gate_in_flight, lambda *a, **k: ""
    try:
        q, _, _ = aw.queue_reading(board, REPO, si_cfg["queue"], check_in,
                                   {k: "dated" for k in waits}, {}, unread=[], gate_names=acfg["pass_gate_names"],
                                   now=at)
    finally:
        aw.gate_in_flight = real_gate
    if q is not None:
        q_start = si.iso(q["start"])
    if q_start is None:
        print("\nReading 2 is not made: the queue reading as it is names no wait")
        return 1
    print(f"\nReading 2, the repeat count for the wait from {q_start}, counted from {si.iso(since)} "
          f"(history computed {points.get('computed_at')}), as it is:")
    repeats(points, raised, acfg, at, since, q_start)
    left = [r for r in (points.get("repeat_spans") or {}).get(args.leave_out) or [] if r.get("repo") == REPO]
    trimmed = {**points, "repeat_spans": {c: [r for r in rows if not (c == args.leave_out and r.get("repo") == REPO)]
                                          for c, rows in (points.get("repeat_spans") or {}).items()}}
    print(f"Reading 2 with the history's {len(left)} span(s) of `{args.leave_out}` in {REPO} left out:")
    repeats(trimmed, raised, acfg, at, since, q_start)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
