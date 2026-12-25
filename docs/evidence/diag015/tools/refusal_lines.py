"""Print every `dispatch_refused` event whose reason is `database_unavailable`, per registered repository.

DIAG-015 evidence. Read-only: it opens each repository's event store and writes nothing.
Usage: python docs/evidence/diag015/tools/refusal_lines.py [--root /Users/brock/GitHub]
The store of a repository is `.git/seldon/events.jsonl` where that exists, else `seldon_events.jsonl`.
"""
import argparse
import json
import pathlib

REPOSITORIES = [
    "aacps-ai-policy", "ai-readiness-kg", "arnold", "critical-thinking-ai", "factory",
    "hazbrief-mcp", "icsp_notebook", "seldon", "squiddy",
]
REASON = "database_unavailable"


def store_of(repo: pathlib.Path) -> pathlib.Path | None:
    for candidate in (repo / ".git" / "seldon" / "events.jsonl", repo / "seldon_events.jsonl"):
        if candidate.is_file():
            return candidate
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="/Users/brock/GitHub")
    args = parser.parse_args()
    for name in REPOSITORIES:
        store = store_of(pathlib.Path(args.root) / name)
        if store is None:
            print(f"{name}: no event store on disk")
            continue
        found = 0
        unparsed = 0
        with store.open(encoding="utf-8", errors="replace") as handle:
            for number, line in enumerate(handle, start=1):
                if REASON not in line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    unparsed += 1
                    continue
                payload = event.get("payload") or {}
                if event.get("event_type") != "dispatch_refused" or payload.get("reason") != REASON:
                    continue
                found += 1
                print(
                    f"{name}:{store.name}:{number} {event.get('timestamp')} task={payload.get('task_id')} "
                    f"session={event.get('session_id')} error={payload.get('error')!r} "
                    f"first_seen={payload.get('first_seen')}"
                )
        print(f"{name}: {found} refusal(s) in {store}; {unparsed} matching line(s) did not parse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
