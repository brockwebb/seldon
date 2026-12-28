"""The model names a session's own turns carry, over every dispatch log kept on this machine (SEL-346, step 2).

    python docs/evidence/served_model_of_a_session/survey.py [ROOT]      # ROOT: the directory of repositories

A launch starts at the dispatcher's `=== <when> | dispatch | ...` line. An own turn is an `assistant` record with no
`parent_tool_use_id`. Only the lines that can hold one are parsed.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HEAD = re.compile(rb"^=== (\S+) \| dispatch \|")
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "GitHub")


def launches(root: Path):
    """`(log, when, [lines worth parsing])` for each launch under `root`."""
    for log in sorted(root.glob("*/logs/dispatch/*.log")):
        when, kept = None, []
        with log.open("rb") as fh:
            for line in fh:
                head = HEAD.match(line)
                if head:
                    if when:
                        yield log, when, kept
                    when, kept = head.group(1).decode(), []
                elif when and line.startswith(b"{") and (
                        b'"assistant"' in line or b'"result"' in line or b'"modelUsage"' in line
                        or b'"init"' in line):
                    kept.append(line)
        if when:
            yield log, when, kept


def main() -> None:
    names, mixes, repos = Counter(), Counter(), Counter()
    odd = []
    for log, when, lines in launches(ROOT):
        repos[log.relative_to(ROOT).parts[0]] += 1
        own, init, result = {}, None, False
        for line in lines:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("type") == "result":
                result = True
            if o.get("type") == "system" and o.get("subtype") == "init":
                init = o.get("model")
            if o.get("type") == "assistant" and not o.get("parent_tool_use_id"):
                m = o.get("message") or {}
                own[m.get("id")] = (m.get("model"), (m.get("usage") or {}).get("output_tokens"),
                                    o.get("error"), str(m.get("content"))[:110])
        turns = Counter(str(v[0]) for v in own.values())
        names.update(turns)
        mixes[(tuple(sorted(turns)), init, "result" if result else "no result")] += 1
        if len(turns) > 1 or set(turns) - {str(init)}:
            odd.append((log.relative_to(ROOT).parts[0], log.name[:40], when, init, dict(turns),
                        [v for v in own.values() if v[0] != init][:2]))
    print("launches:", sum(repos.values()), dict(repos))
    print("own turns by model:", dict(names))
    for k, n in mixes.most_common():
        print(n, k)
    print("launches whose own turns name anything but the init record's model:", len(odd))
    for o in odd:
        print(" ", *o)


if __name__ == "__main__":
    main()
