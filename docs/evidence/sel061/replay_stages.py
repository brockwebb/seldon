"""SEL-061 (AD-031-R7): the replay's rows split by the stage each hit's `why` names, and what the new list displaced.

OLD in each row is the list the session was handed at registration (the touch selection without the previous-task
stage, for every task replayed here); NEW is seldon.yaml's selection with `max_previous_hits: 1`.

Usage: python docs/evidence/sel061/replay_stages.py docs/evidence/sel061/replay_rows.jsonl
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict


def stage(why: str) -> str:
    if not why:
        return "no why (replayed lexical)"
    if "is the latest earlier" in why:
        return "previous"
    if why.startswith("the task cites"):
        return "cited"
    if why.startswith("shares"):
        return "lexical"
    if " was kept on " in why or " was superseded on " in why:
        return "dead_end"
    if why.startswith("names "):
        return "issue_names"
    if " changed " in why:
        return "files"
    return "other"


def main(path: str) -> None:
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    new, gone, added = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for r in rows:
        old_ids = {h["id"] for h in r["old"]}
        new_ids = {h["id"] for h in r["new"]}
        for h in r["new"]:
            a = new[(r["repo"], stage(h["why"]))]
            a[0] += 1
            a[1] += h["opened"]
            if h["id"] not in old_ids:
                b = added[(r["repo"], stage(h["why"]))]
                b[0] += 1
                b[1] += h["opened"]
        for h in r["old"]:
            if h["id"] not in new_ids:
                d = gone[(r["repo"], stage(h["why"]))]
                d[0] += 1
                d[1] += h["opened"]
    for title, t in (("new list, by stage", new), ("in the new list and not the old", added),
                     ("in the old list and not the new (displaced)", gone)):
        print(f"\n### {title}\n\n| repository | stage | hits | opened |\n|---|---|---|---|")
        for (repo, st), (n, o) in sorted(t.items()):
            print(f"| {repo} | {st} | {n} | {o} |")


if __name__ == "__main__":
    main(sys.argv[1])
