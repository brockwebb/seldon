"""DIAG-012: what factory's age watch read of factory's queue at a past moment, with seldon's `premise_until` as it is
and with a stand-in that reads a date followed by a time.

Read-only. Reads every registered repository's board with factory's own readers; factory's event store is cut at --at
(copied to a temporary file), so the board is the one the tick of that moment held. The task files are read as they are
now. The stand-in exists only in this process: it shows what the reading would have been, it is not the fix.

    /opt/anaconda3/bin/python docs/evidence/diag012/tools/replay.py --at 2026-12-16T06:27:33Z
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import age_watch as aw  # noqa: E402
import coordinator_tick as ct  # noqa: E402
import plan_page as pp  # noqa: E402
import silent_intervals as si  # noqa: E402
from seldon.core import stations as S  # noqa: E402

REPO = "factory"
#: the compact forms `date +%Y%m%d%H` and `date +%Y%m%d%H%M` compare against, and an ISO date with a time
STAMP_RE = re.compile(r"\b(20\d{2})(\d{2})(\d{2})(\d{2})(\d{2})?\b")


def stand_in(premise: dict):
    """The moment the check compares against when its command names a time (read as UTC only under `date -u`); any
    other premise goes to seldon's own reader."""
    cmd = premise.get("command") or ""
    m = STAMP_RE.search(cmd)
    if not m:
        return REAL(premise)
    at = datetime(*(int(g or 0) for g in m.groups()))
    at = at.replace(tzinfo=timezone.utc) if "date -u" in cmd else at.astimezone()
    return at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


REAL = S.premise_until


def cut_store(at: datetime) -> Path:
    """Factory's event store up to `at`, in a temporary file."""
    out = Path(tempfile.mkdtemp(prefix="diag012_")) / "events.jsonl"
    with (FACTORY / ".git/seldon/events.jsonl").open() as src, out.open("w") as dst:
        for line in src:
            try:
                when = aw.ts(json.loads(line)["timestamp"])
            except (ValueError, KeyError):
                continue
            if when is not None and when <= at:
                dst.write(line)
    return out


def reading(board, at: datetime, acfg: dict, si_cfg: dict, check_in: str) -> None:
    """Print the watch's reading of the queue at `at` on `board`."""
    qcfg, notes = si_cfg["queue"], []
    waits = aw.premise_waits(board, at, qcfg, check_in, notes=notes)
    held = {k: f"its premise waits until {v['until']}" for k, v in waits.items()}
    # the pass lease is read live, so a gate running now would answer for `at`: the gate reading is left out
    real_gate, aw.gate_in_flight = aw.gate_in_flight, lambda *a, **k: ""
    try:
        q, slots, why = aw.queue_reading(board, REPO, qcfg, check_in, held, {}, unread=notes,
                                         gate_names=acfg["pass_gate_names"], now=at)
    finally:
        aw.gate_in_flight = real_gate
    if q is None:
        print(f"   queue: no waiting work read ({why or 'nothing waits with a slot free'})")
        return
    age = (at - q["start"]).total_seconds() / 3600
    print(f"   waiting: {[(w.code, si.iso(w.ready_at)) for w in q['waiting']]}")
    print(f"   held:    {[(h.code, h.held_off) for h in q['held'] if h.candidate]}")
    print(f"   start {si.iso(q['start'])}, age {age:.3f} h ({age * 3600:.0f} s)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--at", required=True, help="the moment to read (ISO, UTC)")
    at = aw.ts(ap.parse_args().at)
    cfg = ct.load_config(FACTORY / "scripts/coordinator_tick.yaml")
    acfg = aw.load_config(FACTORY / cfg["age_watch"]["config"])
    si_cfg = si.load_config(FACTORY / acfg["silent_intervals_config"])
    cut, real_log = cut_store(at), pp.event_log_of
    pp.event_log_of = lambda path, default: cut if Path(path) == FACTORY else real_log(path, default)
    board = ct.read_board(FACTORY, cfg, at, FACTORY.parent)
    print(f"factory's queue at {si.iso(at)}; event store cut at that moment; code from {FACTORY}")
    for label, fn in (("seldon's premise_until as it is", REAL), ("a reader that takes the time", stand_in)):
        S.premise_until = fn
        print(f"{label}:")
        reading(board, at, acfg, si_cfg, cfg["ooda_name_pattern"])
    S.premise_until = REAL
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
