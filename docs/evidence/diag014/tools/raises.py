"""DIAG-014: every raise of `queue_not_moving` the age watch has on record for one repository, as it recorded it.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/raises.py <repository> [<since ISO>]

Read-only. It reads factory `state/tick.json` `age_watch.raised.queue_not_moving` (the watch's own record of what it
raised, `age_watch.raise_entry`) and prints every field of each entry of the repository, oldest first, then the tick
log lines (`state/tick_log.jsonl`) whose `new` list holds that raise's key, with what the tick said it held or filed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
KIND = "queue_not_moving"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    repo = sys.argv[1]
    since = sys.argv[2] if len(sys.argv) > 2 else ""
    raised = (json.loads((FACTORY / "state/tick.json").read_text()).get("age_watch") or {}).get("raised") or {}
    entries = [x for x in raised.get(KIND) or [] if isinstance(x, dict) and str(x.get("key") or "").startswith(repo + "|")]
    entries = [x for x in entries if str(x.get("at") or "") >= since]
    entries.sort(key=lambda x: str(x.get("at") or ""))
    keys = {x["key"] for x in entries}
    print(f"{len(entries)} raise(s) of {KIND} for {repo} on record" + (f" since {since}" if since else ""))
    for x in entries:
        print("\n" + json.dumps(x, indent=1, sort_keys=True))
    print("\ntick log lines that first held each raise:")
    bad = 0
    for line in (FACTORY / "state/tick_log.jsonl").open():
        try:
            d = json.loads(line)
        except ValueError:
            bad += 1
            continue
        hit = [n for n in d.get("new") or [] if isinstance(n, dict) and n.get("key") in keys]
        for n in hit:
            print(f"  tick {d.get('at')}: {n.get('key')} judgment={n.get('judgment')}; "
                  f"filed={json.dumps(d.get('filed'))[:300]}; held={str(d.get('held') or '')[:200]}")
    print(f"\n{bad} line(s) of the tick log did not parse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
