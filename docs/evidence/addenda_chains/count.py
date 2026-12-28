"""How many open tasks carry three or more addenda, and which files say an addendum was missed, misread or contradicted?

Read only. (1) Every registered repository's task files and event store: an addendum is a file named `<task stem>_ADDENDUM*`;
a task is open when its newest state on the store is not a final one. (2) A word search over every RESULT and task file,
one row per sentence, for a person or a session to read: `hits.csv`. It finds words and decides nothing.

Usage: PYTHONPATH=. python docs/evidence/addenda_chains/count.py <GitHub dir>   -> chains.csv, hits.csv, totals on stdout
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from seldon.core.events import read_events

HERE = Path(__file__).resolve().parent
REPOS = ("seldon", "factory", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "critical-thinking-ai", "icsp_notebook",
         "arnold", "aacps-ai-policy", "red-green-button", "slosh-pipe")
FINAL = {"completed", "withdrawn", "superseded", "discarded", "rejected", "abandoned", "archived"}
#: An addendum near a word for one that did not arrive, was read wrong, or stands against another.
NEAR = r"[^|\n]{0,160}?"
WORDS = (r"(?:miss(?:ed|es)|misread|overlook(?:ed)?|unread|never (?:read|opened|seen)|not (?:read|opened|seen|given|applied)|"
         r"did not (?:read|see|open)|contradict\w*|inconsisten\w*|conflicts? with|disagree\w*|out of order|"
         r"held no addend|none (?:held|existed)|no addend\w+ (?:exist|held|was|were))")
HIT = re.compile(rf"(?i)(?:addend(?:um|a)\b{NEAR}\b{WORDS}|\b{WORDS}{NEAR}\baddend(?:um|a)\b)")
#: Text every check-in task file repeats, not something a session said.
BOILER = re.compile(r"an addendum can amend or SUPERSEDE|Glob and read|Glob for")


def run(job):
    root, name = job
    repo = Path(root) / name
    state, source = {}, {}
    for e in read_events(repo):
        p, kind = e.get("payload") or {}, e.get("event_type")
        aid = p.get("artifact_id") or p.get("task_id")
        if kind == "artifact_created" and p.get("artifact_type") == "ResearchTask":
            props = p.get("properties") or {}
            source[aid] = props.get("source_file") or ""
            state.setdefault(aid, props.get("state") or p.get("state") or "proposed")
        elif kind == "artifact_state_changed" and aid in source:
            state[aid] = p.get("to_state") or p.get("new_state") or state[aid]
        elif kind == "artifact_updated" and aid in source and (p.get("properties") or {}).get("source_file"):
            source[aid] = p["properties"]["source_file"]
    by_stem = {}
    for aid, src in source.items():
        if src:
            by_stem[Path(src).stem] = (aid, state[aid])
    folder = repo / "cc_tasks"
    names = sorted(f.name for f in folder.glob("*.md"))
    addenda = defaultdict(list)
    for n in names:
        if "_ADDENDUM" in n and "RESULT" not in n.split("_ADDENDUM", 1)[1]:
            addenda[n.split("_ADDENDUM", 1)[0]].append(n)
    chains = [{"repo": name, "task": s, "addenda": len(a), "state": by_stem.get(s, ("", "not in the store"))[1],
               "task_id": by_stem.get(s, ("",))[0][:8]} for s, a in addenda.items()]
    hits = []
    for n in names:
        if "_ADDENDUM" in n:
            continue
        for i, line in enumerate((folder / n).read_text(errors="replace").splitlines(), 1):
            m = None if BOILER.search(line) else HIT.search(line)
            if m:
                hits.append({"repo": name, "kind": "RESULT" if "_RESULT" in n else "task", "file": n, "line": i,
                             # arnold is a private repository: the place is kept here and its words are not
                             "text": "" if name == "arnold" else line[max(0, m.start() - 80):m.end() + 160]})
    return name, chains, hits, Counter(state.values()), len(names)


def main():
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(run, [(sys.argv[1], r) for r in REPOS]))
    for out, rows in (("chains.csv", [c for g in got for c in g[1]]), ("hits.csv", [h for g in got for h in g[2]])):
        with (HERE / out).open("w", newline="") as fh:
            w = csv.DictWriter(fh, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print(f"{'repository':22} tasks with: any, 3+ | open with: any, 3+ | word hits")
    total = Counter()
    for name, chains, hits, states, _ in got:
        still = [c for c in chains if c["state"] not in FINAL and c["state"] != "not in the store"]
        row = (len(chains), sum(c["addenda"] > 2 for c in chains), len(still), sum(c["addenda"] > 2 for c in still), len(hits))
        total.update(dict(enumerate(row)))
        print(f"{name:22} {row}  states {dict(states)}")
        for c in still:
            if c["addenda"] > 1:
                print("     open:", c["addenda"], c["state"], c["task_id"], c["task"][:80])
    print("ALL", [total[i] for i in range(5)])


if __name__ == "__main__":
    main()
