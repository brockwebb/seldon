"""List every tool call a Claude Code session made inside a UTC window, from the session transcripts on this machine.

DIAG-015 evidence. Read-only. It answers: what did any session run in the minutes before Neo4j was asked to stop?

    python docs/evidence/diag015/tools/calls_in_window.py --start 2026-12-09T14:00:00 --end 2026-12-09T14:08:00 \
        [--projects ~/.claude/projects] [--word kill --word neo4j ...] [--width 600]

A transcript is every `*.jsonl` under the projects folder (subagents included). Each record carries its own
`timestamp`; a tool call is a `tool_use` block of an assistant record. With `--word`, only calls whose input holds
one of the words (case-insensitive) are printed; the count of all calls in the window is always printed.
Candidate files are those born before the window's end and last written after its start.
"""
import argparse
import datetime
import json
import pathlib


def candidates(projects: pathlib.Path, start: str, end: str) -> list[pathlib.Path]:
    """Transcripts born before the window's end and last written after its start, by the file system's times.

    A grep of the whole store for the hour took over two minutes; the two file times are read without opening a file.
    """
    def epoch(stamp: str) -> float:
        return datetime.datetime.fromisoformat(stamp).replace(tzinfo=datetime.timezone.utc).timestamp()

    first, last = epoch(start), epoch(end)
    found = []
    for path in projects.rglob("*.jsonl"):
        try:
            status = path.stat()
        except OSError as error:
            print(f"# not read: {path}: {error}")
            continue
        born = getattr(status, "st_birthtime", status.st_ctime)
        if born <= last and status.st_mtime >= first:
            found.append(path)
    return sorted(found)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--projects", default=str(pathlib.Path.home() / ".claude" / "projects"))
    parser.add_argument("--word", action="append", default=[])
    parser.add_argument("--width", type=int, default=600)
    args = parser.parse_args()
    projects = pathlib.Path(args.projects).expanduser()
    if not projects.is_dir():
        raise SystemExit(f"no transcripts folder at {projects}")
    words = [word.lower() for word in args.word]
    files = candidates(projects, args.start, args.end)
    rows = []
    total = 0
    unparsed = 0
    for path in files:
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if '"tool_use"' not in line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    unparsed += 1
                    continue
                at = (record.get("timestamp") or "")[:19]
                if not (args.start <= at <= args.end) or record.get("type") != "assistant":
                    continue
                content = (record.get("message") or {}).get("content")
                for block in content if isinstance(content, list) else []:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    total += 1
                    text = json.dumps(block.get("input"), ensure_ascii=False)
                    if words and not any(word in text.lower() for word in words):
                        continue
                    rows.append((at, path.parent.name if path.parent.name != "subagents" else path.parts[-4],
                                 record.get("sessionId"), block.get("name"), text))
    rows.sort()
    for at, project, session, name, text in rows:
        print(f"{at}Z {project} {session} {name}: {text[:args.width]}")
    print(f"# window {args.start}Z to {args.end}Z: {len(files)} transcript(s) were open in the window, {total} tool call(s) in "
          f"the window, {len(rows)} printed (words: {words or 'all'}), {unparsed} tool-call line(s) did not parse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
