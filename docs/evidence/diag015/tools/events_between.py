"""Print each registered repository's events inside a UTC window, one line each, or only their counts by type.

DIAG-015 evidence. Read-only.

    python docs/evidence/diag015/tools/events_between.py --start 2026-12-09T14:00:00 --end 2026-12-09T14:20:00 [--counts]

It shows what the dispatchers did around a Neo4j stop: the last event before it, the refusals, the first event after.
"""
import argparse
import collections
import json
import pathlib

REPOSITORIES = [
    "aacps-ai-policy", "ai-readiness-kg", "arnold", "critical-thinking-ai", "factory",
    "hazbrief-mcp", "icsp_notebook", "seldon", "squiddy",
]
KEEP = ("task_id", "reason", "outcome", "error", "status", "from_state", "to_state", "name")


def store_of(repo: pathlib.Path) -> pathlib.Path | None:
    for candidate in (repo / ".git" / "seldon" / "events.jsonl", repo / "seldon_events.jsonl"):
        if candidate.is_file():
            return candidate
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--root", default="/Users/brock/GitHub")
    parser.add_argument("--counts", action="store_true")
    parser.add_argument("--width", type=int, default=260)
    args = parser.parse_args()
    for name in REPOSITORIES:
        store = store_of(pathlib.Path(args.root) / name)
        if store is None:
            print(f"{name}: no event store on disk")
            continue
        counts: collections.Counter = collections.Counter()
        first = last = None
        unparsed = 0
        prefix_day = args.start[:10]
        with store.open(encoding="utf-8", errors="replace") as handle:
            for number, line in enumerate(handle, start=1):
                if prefix_day not in line and args.end[:10] not in line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    unparsed += 1
                    continue
                at = (event.get("timestamp") or "")[:19]
                if not (args.start <= at <= args.end):
                    continue
                counts[event.get("event_type")] += 1
                first = first or at
                last = at
                if args.counts:
                    continue
                payload = event.get("payload") or {}
                shown = {key: payload[key] for key in KEEP if payload.get(key) is not None}
                print(f"{name}:{number} {at}Z {event.get('event_type')} actor={event.get('actor')} "
                      f"{json.dumps(shown, ensure_ascii=False)[:args.width]}")
        total = sum(counts.values())
        print(f"{name}: {total} event(s) from {first} to {last}; by type: {dict(counts.most_common(8))}; "
              f"{unparsed} line(s) of those days did not parse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
