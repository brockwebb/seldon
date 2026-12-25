"""DIAG-014: factory's own reading of one repository's build queue, made again at a past tick.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/replay.py --now <the tick's clock reading, ISO UTC>
        [--read-at <when the tick read the event store; default --now>] [--code <a directory holding factory's
        scripts/ as of some commit; default the primary's>] [--slots N] [--repo factory]

Read-only. The repository's event store is cut at --read-at into a temporary file (as seldon DIAG-012's and DIAG-013's
replays do) and factory's own code makes the reading: `coordinator_tick.read_board`, `age_watch.premise_waits`,
`age_watch.queue_reading` and `age_watch.queue_episodes`. Nothing of factory is written.

Why two moments: a tick ages every wait at the clock reading its pages build began with (--now) and reads the stores a
little later (--read-at); factory DIAG-042 condition 2 found the same of the pass lease.

Why --code: the watch's code changed on the day read (FAC-630 at 19:04:37Z and FAC-631 at 19:27:23Z, 2026-12-25), so a
raise is replayed once with the code that made it and once with today's. `git archive <commit> scripts` gives the
directory; its own YAML files are the settings of that commit.

Stand-ins, each because the live file says nothing of the past moment, and each said in the output:
- the slots are `silent_intervals.committed_slots` at --now (the repository's own `seldon.yaml` history), or --slots;
- the pass lease is not read (`gate_in_flight` answers ""): a gate running today would otherwise answer for then;
- the last pass record's not-a-candidate refusals are not read (`pass_not_candidates` answers none): the record on disk
  is today's.
"""
from __future__ import annotations

import argparse
import inspect
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
FACTORY = ROOT / "factory"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", required=True)
    ap.add_argument("--read-at", default="")
    ap.add_argument("--code", default=str(FACTORY / "scripts"))
    ap.add_argument("--slots", type=int, default=0)
    ap.add_argument("--repo", default="factory")
    ap.add_argument("--full", action="store_true", help="print every waiting task, not the first eight")
    args = ap.parse_args()
    code = Path(args.code)
    sys.path.insert(0, str(code))
    import age_watch as aw  # noqa: E402
    import coordinator_tick as ct  # noqa: E402
    import plan_page as pp  # noqa: E402
    import silent_intervals as si  # noqa: E402

    now = aw.ts(args.now)
    read_at = aw.ts(args.read_at) if args.read_at else now
    name = args.repo
    path = ROOT / name
    cfg = ct.load_config(code / "coordinator_tick.yaml")
    acfg = aw.load_config(code / Path(cfg["age_watch"]["config"]).name)
    si_cfg = si.load_config(code / Path(acfg["silent_intervals_config"]).name)
    qcfg, check_in = si_cfg["queue"], cfg["ooda_name_pattern"]

    # the store cut at the moment the tick read it
    real_log = pp.event_log_of
    live = real_log(path, si_cfg.get("event_log_default", "seldon_events.jsonl"))
    cut = Path(tempfile.mkdtemp(prefix="diag014_")) / "events.jsonl"
    kept = bad = 0
    with live.open() as src, cut.open("w") as dst:
        for line in src:
            try:
                when = aw.ts(json.loads(line)["timestamp"])
            except (ValueError, KeyError):
                bad += 1
                continue
            if when is not None and when <= read_at:
                dst.write(line)
                kept += 1
    pp.event_log_of = lambda p, default: cut if Path(p) == path else real_log(p, default)

    # the slots of the moment, from the repository's own history
    slots, slots_from = args.slots, "--slots"
    if not slots:
        changes, why = si.committed_slots(path, now) if hasattr(si, "committed_slots") else (None, "no reader")
        if changes is None:
            print(f"the slots at {args.now} could not be read ({why}); give --slots")
            return 2
        slots = changes[-1][2] if changes else si.SLOTS_DEFAULT
        slots_from = f"seldon.yaml history ({changes[-1][3]} at {si.iso(changes[-1][0])})" if changes else "the default"
    real_disp = aw.dispatcher_of

    def disp(p):
        block = real_disp(p)
        if block is not None and Path(p) == path:
            block = {**block, "max_parallel": slots}
        return block

    aw.dispatcher_of = disp
    aw.gate_in_flight = lambda *a, **k: ""
    aw.pass_not_candidates = lambda *a, **k: (None, {})

    board = ct.read_board(FACTORY, cfg, now, ROOT)
    repo = board.repos[name]
    print(f"{name} read as the tick of {si.iso(now)} read it: store cut at {si.iso(read_at)} ({kept} events kept, "
          f"{bad} unparsed); code {code}; slots {slots} from {slots_from}; lease and last pass record not read")

    notes: list = []
    waits = aw.premise_waits(board, now, qcfg, check_in, notes=notes)
    held = {k: f"its premise waits until {v['until']}" for k, v in waits.items()}
    running = [t for t in repo.tasks.values() if t.state in qcfg["running_states"]]
    print("\nrunning on the board:")
    for t in running:
        la = t.launches[-1][0] if t.launches else None
        print(f"  {t.code or t.id[:8]} ({t.id[:8]}) {t.state} since {si.iso(t.state_at)}, last launch {si.iso(la)}, "
              f"finishes on record {len(t.finishes)}")
    la, fi = aw.last_build_move(repo, check_in)
    print(f"last build launch {si.iso(la)}; last build finish on record {si.iso(fi)}")
    # the newest move out of a running state the store holds for a build that no `dispatch_finished` follows yet
    import re
    rx = re.compile(check_in)
    late = []
    for t in repo.tasks.values():
        if rx.match(t.name or "") or t.state in qcfg["running_states"] or not t.launches:
            continue
        last_launch = t.launches[-1][0]
        if not any(f[0] >= last_launch for f in t.finishes) and t.state_at and t.state_at >= last_launch:
            late.append((t.state_at, t.code or t.id[:8], t.state))
    for at, code_, st in sorted(late)[-3:]:
        print(f"  a build that left running with no finish event in the cut store: {code_} -> {st} at {si.iso(at)}")

    kw = {"unread": notes, "gate_names": acfg.get("pass_gate_names"), "now": now, "si_cfg": si_cfg}
    sig = inspect.signature(aw.queue_reading).parameters
    kw = {k: v for k, v in kw.items() if k in sig}
    q, n_slots, why = aw.queue_reading(board, name, qcfg, check_in, held, {}, **kw)
    if q is None:
        print(f"\nqueue reading: none ({why or 'no build work waits with a slot free'})")
    else:
        age = (now - q["start"]).total_seconds()
        print(f"\nqueue reading: {len(q['waiting'])} waiting, {q['running']} of {n_slots} slot(s) running; start "
              f"{si.iso(q['start'])} (last move {si.iso(q['last_move'])}); wall age at the clock reading {age:.0f} s "
              f"({age / 3600:.3f} h)")
        show = q["waiting"] if args.full else q["waiting"][:8]
        for w in show:
            print(f"  waiting {w.code}: ready {si.iso(w.ready_at)}, last refused {w.refusal or '-'}")
        if len(q["waiting"]) > len(show):
            print(f"  ... and {len(q['waiting']) - len(show)} more")
        for b in q.get("behind") or []:
            print(f"  behind (not counted) {b.code}: behind the running {', '.join(b.behind)}")
        for h in q["held"]:
            print(f"  held {h.code}: {h.held_off}")

    kw = {"notes": notes}
    eps = aw.queue_episodes(board, now, acfg, si_cfg, check_in, held, **kw)
    mine = [e for e in eps if e["repo"] == name]
    print(f"\nqueue episode(s) of {name}: {len(mine)}")
    for e in mine:
        for k in sorted(e):
            v = e[k]
            print(f"  {k}: {json.dumps(v, default=str)[:900]}")
    if notes:
        print("\nnotes:")
        for n in dict.fromkeys(notes):
            if name in n:
                print(f"  {n[:300]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
