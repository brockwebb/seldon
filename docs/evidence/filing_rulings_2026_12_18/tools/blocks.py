"""SEL-263: the merge-blocked dispatch_finished events for seldon in FAC-349's window, each with its reason and
whether another task's session was running at its finish (the second lane's possible part in it)."""
import json, sys
from datetime import datetime, timezone

def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None

store, lo, hi = sys.argv[1], ts(sys.argv[2]), ts(sys.argv[3])
evs = []
with open(store) as f:
    for line in f:
        line = line.strip()
        if line:
            evs.append(json.loads(line))

fins = [e for e in evs if e.get("event_type") == "dispatch_finished"]
if "--shape" in sys.argv:
    b = [e for e in fins if (e.get("payload") or {}).get("outcome") == "merge_blocked"]
    print(json.dumps(b[-1], indent=1)[:4000])
    sys.exit(0)

# session intervals: dispatch_launched -> the next dispatch_finished of the same task
launches = [e for e in evs if e.get("event_type") == "dispatch_launched"]
intervals = []
for l in launches:
    tid = (l.get("payload") or {}).get("task_id")
    t0 = ts(l.get("timestamp"))
    end = None
    for f in fins:
        if (f.get("payload") or {}).get("task_id") == tid and ts(f.get("timestamp")) >= t0:
            end = ts(f.get("timestamp"))
            break
    intervals.append((tid, t0, end, (l.get("payload") or {})))

merged = blocked = 0
for f in fins:
    p = f.get("payload") or {}
    at = ts(f.get("timestamp"))
    if not (lo <= at <= hi) or p.get("outcome") not in ("merged", "merge_blocked"):
        continue
    if p["outcome"] == "merged":
        merged += 1
        continue
    blocked += 1
    tid = p.get("task_id")
    mine = [i for i in intervals if i[0] == tid and i[1] <= at and (i[2] is None or i[2] >= at)]
    start = max((i[1] for i in mine), default=None)
    overlap = sorted({i[0][:8] for i in intervals if i[0] != tid and start and i[1] < at
                      and (i[2] is None or i[2] > start)})
    merge = p.get("merge") or {}
    print(f"{f['timestamp']}  task {str(tid)[:8]}  src={str(p.get("source_file"))[9:80]}")
    print(f"    reason={merge.get('reason') or p.get('reason')}  red_class={merge.get('red_class')}  "
          f"files={merge.get('files')}  failed={str(merge.get('failed') or merge.get('failed_tests') or '')[:200]}")
    print(f"    merge keys={sorted(merge)}")
    print(f"    session started {start}  other tasks running in that interval: {overlap or 'none'}")
print(f"merged {merged}, merge_blocked {blocked}")
