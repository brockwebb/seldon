"""SEL-165 Part A steps 1 and 4, read-only: in every repository with `logs/dispatch/`, the launches with three or more
`classifier_block` events, and every `dispatch_finished` recorded `classifier_breaker` re-read with the new reader
(`stations.breaker_in_cli_record`) and with the transport reading (`interruption.read_tail`). No record is written.

The launch's byte offset is not on the record, so each finish's segment is found in its log: the `=== ... | dispatch
| ...` header whose segment holds a record with the finish's `child_session_id` as its `session_id`; failing that, the
last header before the finish's time.

Usage: PYTHONPATH=<seldon checkout> python reread.py <root holding the repositories>
"""
import collections
import glob
import json
import sys
from pathlib import Path

from seldon.core import interruption as INT
from seldon.core import stations as QS
from seldon.core.events import read_events

BREAKER = QS.CLASSIFIER_BREAKER_TEXT


def segments(log: Path):
    """[(header_ts, lines)] per launch in `log`."""
    out = []
    for ln in log.read_text(encoding="utf-8", errors="replace").split("\n"):
        if ln.startswith("=== ") and " | dispatch | " in ln:
            out.append((ln[4:].split(" | ")[0], []))
        elif out:
            out[-1][1].append(ln)
    return out


def segment_for(log: Path, child: str, finished_at: str):
    segs = segments(log)
    for ts, lines in segs:
        if any(f'"session_id":"{child}"' in x or f'"session_id": "{child}"' in x for x in lines):
            return ts, lines, "session_id"
    before = [s for s in segs if s[0] <= finished_at]
    if before:
        return before[-1][0], before[-1][1], "last header before the finish"
    return None, [], "no header"


def where(lines):
    kinds = collections.Counter()
    for x in lines:
        if BREAKER not in x:
            continue
        try:
            o = json.loads(x)
            kinds[str(o.get("type"))] += 1
        except ValueError:
            kinds["plain"] += 1
    return dict(kinds)


root = Path(sys.argv[1])
for d in sorted(glob.glob(str(root / "*" / "logs" / "dispatch"))):
    proj = Path(d).parents[1]
    try:
        events = read_events(proj)
    except Exception as exc:  # named, not hidden: a store this script cannot read is reported and skipped
        print(f"{proj.name}: event store unreadable: {type(exc).__name__}: {str(exc)[:160]}")
        continue
    blocks = collections.Counter((e.get("payload") or {}).get("child_session_id") for e in events
                                 if e.get("event_type") == QS.EVENT_CLASSIFIER_BLOCK)
    fins = {(e.get("payload") or {}).get("child_session_id"): e for e in events
            if e.get("event_type") == "dispatch_finished"}
    many = {k: v for k, v in blocks.items() if v >= 3}
    print(f"{proj.name}: classifier_block events {sum(blocks.values())}; launches with three or more: {len(many)}")
    for child, n in sorted(many.items(), key=lambda kv: -kv[1]):
        fp = (fins.get(child) or {}).get("payload") or {}
        found = None
        if fp.get("log_path") and (proj / fp["log_path"]).is_file():
            _ts, lines, _how = segment_for(proj / fp["log_path"], child, str(fins[child].get("timestamp")))
            found = QS.breaker_in_cli_record(lines)
        print(f"  launch {str(child)[:8]} blocks {n} outcome {fp.get('outcome')} exit {fp.get('exit_code')} "
              f"cli breaker record: {found}")
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") != "dispatch_finished" or p.get("outcome") != "classifier_breaker":
            continue
        log = proj / (p.get("log_path") or "")
        if not p.get("log_path") or not log.is_file():
            print(f"  classifier_breaker {str(p.get('task_id'))[:8]}: log {p.get('log_path')} not on disk")
            continue
        ts, lines, how = segment_for(log, p.get("child_session_id"), str(e.get("timestamp")))
        tail = INT.read_tail(lines, INT.load_settings(None))
        found = QS.breaker_in_cli_record(lines)
        print(f"  classifier_breaker {str(e.get('timestamp'))[:19]} task {str(p.get('task_id'))[:8]} "
              f"exit {p.get('exit_code')} blocks {p.get('classifier_blocks')} result_present {p.get('result_present')}"
              f" | segment {ts} ({how}) | breaker text in {where(lines)} | new reader: {found} | transport: "
              f"{tail['transport_error'] or ''} retries_exhausted={tail['retries_exhausted']} | log {p['log_path']}")
