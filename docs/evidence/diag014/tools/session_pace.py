"""DIAG-014: whether sessions themselves ran slower on the loaded days: wall seconds per thousand tokens, per UTC day.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/session_pace.py <repository> [<repository> ...]

Read-only. Each `dispatch_finished` of the named repositories' stores that carries `wall_clock_s` and a spend reading
with its tokens (`spend.actual`, the launch's tokens as seldon's SEL-158 records them) gives one pace: wall
seconds per thousand tokens. A session does about the same work per token whatever the machine does, so a pace that
rises with the load is the machine's share of its wall time (its tests, its gate, its tools), not the model's.

Per day: finishes read, merged finishes, the median and 80th percentile pace, the median wall seconds, and the wall
hours all sessions took together. Finishes with no token reading are counted and left out of the pace.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")


def pct(values: list, p: float) -> float:
    v = sorted(values)
    return v[min(len(v) - 1, int(round(p * (len(v) - 1))))]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    days = defaultdict(lambda: {"n": 0, "merged": 0, "pace": [], "wall": [], "no_tokens": 0})
    for repo in sys.argv[1:]:
        # the store is in git's common directory after a cut-over (seldon AD-040-R1), else in the checkout
        store = next((s for s in (ROOT / repo / ".git/seldon/events.jsonl", ROOT / repo / "seldon_events.jsonl")
                      if s.is_file()), None)
        if store is None:
            print(f"note: {repo} has no store at either place; left out")
            continue
        for line in store.open():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("event_type") != "dispatch_finished":
                continue
            p = ev.get("payload") or {}
            wall = p.get("wall_clock_s")
            if not isinstance(wall, (int, float)) or wall <= 0:
                continue
            d = days[str(ev.get("timestamp"))[:10]]
            d["n"] += 1
            d["merged"] += 1 if p.get("outcome") == "merged" else 0
            d["wall"].append(float(wall))
            tokens = (p.get("spend") or {}).get("actual")
            if isinstance(tokens, (int, float)) and tokens > 0:
                d["pace"].append(float(wall) / (float(tokens) / 1000.0))
            else:
                d["no_tokens"] += 1
    print(f"repositories: {', '.join(sys.argv[1:])}")
    print("day        | finishes | merged | pace s per 1k tokens: median, p80 (n) | median wall s | wall hours, all")
    for day in sorted(days):
        d = days[day]
        pace = (f"{statistics.median(d['pace']):5.1f}, {pct(d['pace'], 0.8):5.1f} ({len(d['pace'])})"
                if d["pace"] else "-")
        print(f"{day} | {d['n']:8d} | {d['merged']:6d} | {pace:<37} | {statistics.median(d['wall']):13.0f} | "
              f"{sum(d['wall']) / 3600:6.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
