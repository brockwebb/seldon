"""What every kept dispatch log says about prompts, fast mode and model switches (SEL-361, Part A).

    python -I docs/evidence/launch_settings/logs.py [ROOT]      # ROOT: the directory of repositories

Only the lines that can hold an answer are parsed: the session's `init` and `result` records, the CLI's own `system`
records that are not progress, and calls of the tools that ask a person. Read-only.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "GitHub")
HEAD = re.compile(rb"^=== (\S+) \| dispatch \|")
ASKS = ("AskUserQuestion", "ExitPlanMode", "EnterPlanMode")
WANTED = re.compile(rb'"subtype":\s*"(?!thinking_tokens|hook_|task_)|"type":\s*"result"|"name":\s*"('
                    + "|".join(ASKS).encode() + rb')"|"type":\s*"control_request"')


def main() -> None:
    n = Counter()
    systems, fast, why, asks, denials, offered, notes = (Counter() for _ in range(7))
    for log in sorted(ROOT.glob("*/logs/dispatch/*.log")):
        repo = log.relative_to(ROOT).parts[0]
        with log.open("rb") as fh:
            for line in fh:
                if HEAD.match(line):
                    n["launches"] += 1
                    continue
                if not line.startswith(b"{") or not WANTED.search(line):
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    n["unreadable lines"] += 1
                    continue
                kind, sub = o.get("type"), o.get("subtype")
                if kind == "system":
                    systems[sub] += 1
                    if sub == "init":
                        fast[("init", o.get("fast_mode_state"))] += 1
                        for t in ASKS:
                            offered[t] += t in (o.get("tools") or [])
                    elif sub not in ("status", "api_retry"):
                        notes[(sub, repo, str(o.get("message") or o.get("text") or o.get("decision_reason")
                                              or o.get("content") or "")[:150])] += 1
                elif kind == "result":
                    n["results"] += 1
                    fast[("result", o.get("fast_mode_state"))] += 1
                    why[o.get("fast_mode_disabled_reason")] += 1
                    for d in o.get("permission_denials") or []:
                        denials[(repo, d.get("tool_name"), str((d.get("tool_input") or {}))[:110])] += 1
                elif kind == "control_request":
                    n["control_request"] += 1
                elif kind == "assistant":
                    for c in (o.get("message") or {}).get("content") or []:
                        if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in ASKS:
                            asks[(repo, log.name[:60], c["name"])] += 1
    for title, c in (("counts", n), ("system records", systems), ("fast_mode_state", fast),
                     ("fast_mode_disabled_reason", why), ("asking tools offered at init", offered),
                     ("calls of a tool that asks", asks), ("permission_denials", denials), ("other system records", notes)):
        print(f"{title}: {len(c)} kind(s), {sum(c.values())} in all")
        for k, v in c.most_common(25):
            print("  ", v, k)


if __name__ == "__main__":
    main()
