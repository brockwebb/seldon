"""DIAG-011, read-only: the tool calls in a session's stream log that name a `.env`, with every value redacted.

Usage: python docs/evidence/diag011/tools/env_calls.py <session log>
Nothing a key could be is printed: anything after `=` on a KEY/TOKEN/PASSWORD name and any `sk-ant-` run is replaced.
"""
import json
import re
import sys

#: A value runs to the end of its line: a real newline, or the two characters `\n` inside a JSON-encoded string. The
#: first form of this pattern stopped at a quote character and so printed the tail of a value that held one; a value
#: is now replaced whole, whatever it holds.
REDACT = [
    (re.compile(r"((?:API_KEY|AUTH_TOKEN|PASSWORD|PASS|USERNAME|USER)\s*=\s*)(?:(?!\\n)[^\n])*"), r"\1<redacted>"),
    (re.compile(r"sk-ant-[A-Za-z0-9_\-]+"), "<redacted-key>"),
]


def clean(text: str, limit: int = 900) -> str:
    for pattern, repl in REDACT:
        text = pattern.sub(repl, text)
    return text if len(text) <= limit else text[:limit] + f"... (+{len(text) - limit} chars)"


calls = {}
with open(sys.argv[1], encoding="utf-8", errors="replace") as fh:
    for number, line in enumerate(fh, 1):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        message = row.get("message") or {}
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                text = json.dumps(block.get("input"), sort_keys=True)
                if ".env" in text:
                    calls[block.get("id")] = number
                    print(f"--- line {number} tool_use {block.get('name')} ts={row.get('timestamp')}")
                    print("   ", clean(text))
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                inner = block.get("content")
                text = inner if isinstance(inner, str) else json.dumps(inner)
                print(f"--- line {number} tool_result for line {calls[block.get('tool_use_id')]} ts={row.get('timestamp')}")
                print("   ", clean(text, 600))
