"""SEL-370: the per-task table of replay.md, from replay.json (and replay_control.json): the hits that come in and go
out under the list of three; `u` marks a dropped hit the task's own `Recall used:` line named."""
import json
import re
from pathlib import Path

here = Path(__file__).parent


def short(i):
    repo, _, rest = i.partition(":")
    m = re.match(r"\d{4}-\d\d-\d\d_([A-Za-z]+-\d+\w*?(?:-F\d+(?:R\d*)?)?)_", rest)
    return f"{repo}:{m.group(1) if m else rest[:40]}"


for f in ("replay.json", "replay_control.json"):
    for p in json.loads((here / f).read_text())["projects"]:
        print(f"\n### {p['project']}\n\n| Task | Before | After | In | Out |\n|---|---|---|---|---|")
        for t in p["tasks"]:
            b, a = [x[0] for x in t["before"]], [x[0] for x in t["three"]]
            used = set(t["used"] or [])
            print(f"| {short('x:' + t['task']).split(':')[1]} | {len(b)} | {len(a)} | "
                  f"{', '.join(short(x) for x in a if x not in b) or '-'} | "
                  f"{', '.join(short(x) + (' **u**' if x in used else '') for x in b if x not in a) or '-'} |")
