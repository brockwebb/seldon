"""SEL-302 Part A, step 1: every Bash or Monitor command in the dispatched sessions' logs that names a signalling program.

    python docs/evidence/guard_signals/extract.py <out.jsonl> [<logs root>]

Reads only `<root>/*/logs/dispatch/*.log` (stream-json) and writes one row per tool call: repo, log, time, session, id,
the session's worktree and scratch folder as its log's own text shows them, and the command. Selection is by a word
match (`pkill`, `killall`, `kill`), so a command that only prints the word is in; `replay.py` sorts them.
"""
import json
import re
import sys
from pathlib import Path

WORD = re.compile(r"(?<![\w-])(?:pkill|killall|kill)(?![\w-])")
MARK = ('kill',)


def rows(log: Path):
    seen, cwd, session, at = set(), None, None, None
    with log.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.startswith("{"):
                continue
            if '"subtype":"init"' in line:
                rec = json.loads(line)
                cwd, session = rec.get("cwd"), rec.get("session_id")
                continue
            if '"timestamp"' in line:
                m = re.search(r'"timestamp":"([^"]+)"', line)
                at = m.group(1) if m else at
            if "kill" not in line or '"assistant"' not in line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("type") != "assistant":
                continue
            content = (rec.get("message") or {}).get("content")
            for b in content if isinstance(content, list) else []:
                if not isinstance(b, dict) or b.get("type") != "tool_use" or b.get("name") not in ("Bash", "Monitor"):
                    continue
                command = (b.get("input") or {}).get("command")
                if b.get("id") in seen or not isinstance(command, str) or not WORD.search(command):
                    continue
                seen.add(b.get("id"))
                yield {"repo": log.parts[-4], "log": log.name, "at": rec.get("timestamp") or at,
                       "session": rec.get("session_id") or session, "id": b.get("id"), "cwd": cwd, "command": command}


def main() -> int:
    out, root = Path(sys.argv[1]), Path(sys.argv[2] if len(sys.argv) > 2 else Path.home() / "GitHub")
    logs = sorted(root.glob("*/logs/dispatch/*.log"))
    n = 0
    with out.open("w", encoding="utf-8") as fh:
        for log in logs:
            for row in rows(log):
                fh.write(json.dumps(row) + "\n")
                n += 1
    print(f"{len(logs)} logs, {n} calls")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
