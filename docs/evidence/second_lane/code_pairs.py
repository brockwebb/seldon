"""SEL-311: which overlapping launch intervals were of two tasks that both changed a file under `seldon/`.

Uses SEL-179's own `intervals` and `overlaps`. "Changed" is read from git: the fast-forward of main that landed the task, from main's
reflog (old tip..new tip), because merges before SEL-373 recorded no `merged_onto`. It is not the Touches header, which is
what SEL-179's sensor reads; a task with no merge in the window falls back to that header.
    python docs/evidence/second_lane/code_pairs.py <events.jsonl> <cc_tasks dir> <since> <until>
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sensors", HERE.parent / "sel179" / "sensors.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

store, tasks, since, until = Path(sys.argv[1]), Path(sys.argv[2]), S.ts(sys.argv[3]), S.ts(sys.argv[4])
events = [json.loads(x) for x in store.read_text(encoding="utf-8").splitlines() if x.strip()]
events = sorted((e for e in events if e.get("timestamp") and since <= S.ts(e["timestamp"]) <= until),
                key=lambda e: e["timestamp"])
ivs = S.intervals(events, until)
merges = {}
for e in events:
    p = e.get("payload") or {}
    if e["event_type"] == "dispatch_finished" and p.get("outcome") == "merged":
        merges[p["task_id"]] = p["merge"]


log = subprocess.run(["git", "reflog", "show", "main", "--format=%H"], capture_output=True, text=True, check=True).stdout
tips = log.split()
before = {new: old for new, old in zip(tips, tips[1:])}


def under_seldon(iv):
    commit = (merges.get(iv["task"]) or {}).get("commit")
    if commit in before:
        r = subprocess.run(["git", "diff", "--name-only", f"{before[commit]}..{commit}", "--", "seldon/"],
                           capture_output=True, text=True, check=True)
        return tuple(r.stdout.split()), "git"
    f = tasks / Path(iv["file"]).name
    t = S._TOUCHES.search(f.read_text(encoding="utf-8")) if f.is_file() else None
    return tuple(x for x in (y.strip().strip("`") for y in (t.group(1) if t else "").split(",")) if x.startswith("seldon/")), "Touches"


code = {iv["task"]: under_seldon(iv) for iv in ivs}
pairs = [(a, b) for i, a in enumerate(ivs) for b in ivs[i + 1:] if S.overlaps(a, b)]
both = [(a, b) for a, b in pairs if code[a["task"]][0] and code[b["task"]][0]]
one = sum(bool(code[a["task"]][0]) != bool(code[b["task"]][0]) for a, b in pairs)
print(f"launch intervals {len(ivs)}; overlapping pairs {len(pairs)}; both changed seldon/: {len(both)}; "
      f"one did: {one}; neither: {len(pairs) - len(both) - one}")
# time with two running: sweep over the intervals
edges = sorted([(iv["start"], 1) for iv in ivs] + [(iv["end"], -1) for iv in ivs], key=lambda x: (x[0], x[1]))
at, n, spent = since, 0, {}
for t, d in edges + [(until, 0)]:
    spent[n] = spent.get(n, 0) + (t - at).total_seconds() / 3600
    at, n = t, n + d
print("hours by number running:", {k: round(v, 1) for k, v in sorted(spent.items())})
for a, b in pairs:
    s, e = max(a["start"], b["start"]), min(a["end"], b["end"])
    tag = "BOTH" if (a, b) in both else "    "
    print(f"{tag} {s:%m-%d %H:%M}-{e:%H:%M}  {Path(a['file']).name[11:60]} [{code[a['task']][1]}: {len(code[a['task']][0])}] | "
          f"{Path(b['file']).name[11:60]} [{code[b['task']][1]}: {len(code[b['task']][0])}]")
    if (a, b) in both:
        print("       first:", *code[a["task"]][0], "\n       second:", *code[b["task"]][0])
