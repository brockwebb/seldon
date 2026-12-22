"""DIAG-013: the earlier events of the family `waiting_queue@<repository>` that factory's age watch counts, listed.

    /opt/anaconda3/bin/python docs/evidence/diag013/tools/family_events.py <repository> <since ISO> [<now ISO>]

Read-only. It reads what `age_watch.family_events` reads (factory `state/age_watch.json` `repeat_spans`, the waits a
person or a Desktop thread ended; and `state/tick.json` `age_watch.raised`, the watch's own raises), keeps the ones of
the repository that ended or were raised at or after `since` and inside the repeat window, and prints each with where
it came from, then the merged events as the watch's own rule merges them (overlapping spans are one event).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import age_watch as aw  # noqa: E402
import coordinator_tick as ct  # noqa: E402


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    repo, since = sys.argv[1], aw.ts(sys.argv[2])
    now = aw.ts(sys.argv[3]) if len(sys.argv) > 3 else datetime.now(timezone.utc)
    cfg = ct.load_config(FACTORY / "scripts/coordinator_tick.yaml")
    acfg = aw.load_config(FACTORY / cfg["age_watch"]["config"])
    window = now - timedelta(days=float(acfg["repeat_window_days"]))
    points = json.loads((FACTORY / "state/age_watch.json").read_text())
    raised = (json.loads((FACTORY / "state/tick.json").read_text()).get("age_watch") or {}).get("raised") or {}
    fam = "waiting_queue"
    print(f"family {fam}@{repo}; window from {aw.iso(window)}; since {aw.iso(since)}; now {aw.iso(now)}; "
          f"repeat_count {acfg['repeat_count']}; history computed {points.get('computed_at')}")
    spans = []
    for cat, rows in (points.get("repeat_spans") or {}).items():
        if aw.family_of(cat, acfg) != fam:
            continue
        for r in rows:
            a, b = aw.ts(r.get("start")), aw.ts(r.get("end"))
            if r.get("repo") != repo or b is None or b < window or b < since:
                continue
            spans.append((a or b, b, f"history ({cat}): a wait a person or a Desktop thread ended"))
    for cat, entries in raised.items():
        if aw.family_of(cat, acfg) != fam:
            continue
        for x in entries or []:
            at = aw.raise_at(x)
            if at is None or at < window or at < since:
                continue
            if not isinstance(x, dict) or not x.get("key"):
                spans.append((at, at, f"raise ({cat}): a bare time"))
                continue
            r, start = aw.entry_repo_start(x)
            if r == repo:
                spans.append((start or at, at, f"raise ({cat}): {x.get('key')}"))
    spans.sort(key=lambda s: (s[0], s[1]))
    print(f"\n{len(spans)} span(s):")
    for a, b, what in spans:
        print(f"  {aw.iso(a)} -> {aw.iso(b)}  {(b - a).total_seconds() / 3600:6.3f} h  {what}")
    events, end = [], None
    for a, b, _ in spans:
        if end is None or a > end:
            events.append([a, b])
            end = b
        else:
            end = max(end, b)
            events[-1][1] = end
    print(f"\n{len(events)} event(s) after merging overlapping spans:")
    for a, b in events:
        print(f"  {aw.iso(a)} -> {aw.iso(b)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
