"""What each repository's dispatcher did on every fire inside a UTC window, from its own log and that log's rotations.

DIAG-015 evidence. Read-only.

    python docs/evidence/diag015/tools/fires_around.py --start 2026-12-09T13:55:00 --end 2026-12-09T14:25:00 [--summary]

A fire is a `=== <UTC> | seldon-dispatch fire` line of `logs/seldon_dispatch.log` or `logs/dispatch/seldon_dispatch.*.log`;
its reading is classed by the lines under it:
  refused   a line holding `database_unavailable` and `refused`
  stopped   `dispatch is stop_file` (the operator's stop file: nothing is evaluated, the database is not opened)
  disabled  `dispatch is disabled` (the repository's dispatch is switched off in its configuration)
  again     `database available again`
  other     anything else (a pass that reached the database, or a lease held by another pass)
With `--summary` one line per repository is printed; without it, one line per fire.
"""
import argparse
import collections
import pathlib
import re

REPOSITORIES = [
    "aacps-ai-policy", "ai-readiness-kg", "arnold", "critical-thinking-ai", "factory",
    "hazbrief-mcp", "icsp_notebook", "seldon", "squiddy",
]
FIRE = re.compile(r"^=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)Z \| seldon-dispatch fire")


def logs_of(repo: pathlib.Path) -> list[pathlib.Path]:
    found = sorted((repo / "logs" / "dispatch").glob("seldon_dispatch.*.log"))
    current = repo / "logs" / "seldon_dispatch.log"
    return found + ([current] if current.is_file() else [])


def reading_of(body: list[str]) -> str:
    text = "\n".join(body)
    if "database_unavailable" in text and "refused" in text:
        return "refused"
    if "dispatch is stop_file" in text:
        return "stopped"
    if "dispatch is disabled" in text:
        return "disabled"
    if "database available again" in text:
        return "again"
    return "other"


def fires(repo: pathlib.Path, start: str, end: str):
    for log in logs_of(repo):
        at, body = None, []
        with log.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = FIRE.match(line)
                if match:
                    if at and start <= at <= end:
                        yield at, reading_of(body), (body[0] if body else "")
                    at, body = match.group(1), []
                elif not line.startswith("=== rc="):
                    body.append(line.rstrip("\n"))
        if at and start <= at <= end:
            yield at, reading_of(body), (body[0] if body else "")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--root", default="/Users/brock/GitHub")
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    for name in REPOSITORIES:
        repo = pathlib.Path(args.root) / name
        if not logs_of(repo):
            print(f"{name}: no dispatcher log on disk")
            continue
        rows = sorted(set(fires(repo, args.start, args.end)))
        counts = collections.Counter(reading for _, reading, _ in rows)
        if not args.summary:
            for at, reading, first in rows:
                print(f"{name} {at}Z {reading}: {first[:150]}")
        span = f"{rows[0][0]}Z to {rows[-1][0]}Z" if rows else "none"
        refused = [at for at, reading, _ in rows if reading == "refused"]
        print(f"{name}: {len(rows)} fire(s), {span}; {dict(counts)}; refused at {refused or 'no fire'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
