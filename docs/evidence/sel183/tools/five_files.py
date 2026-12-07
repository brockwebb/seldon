"""SEL-183: the five profiled scaffold files side by side: where their seconds go, from the instrumented runs."""
import json
import subprocess
import sys

RUNS = [("test_dispatch_launch", "/tmp/sel183/proc.jsonl", "/tmp/sel183/tests.jsonl")]
for stem in ("test_dispatch_parallel", "test_sel054_identity_and_controls", "test_sel098_kept_hold",
             "test_sel024_gate_record"):
    RUNS.append((stem, f"/tmp/sel183/instr4/{stem}.proc.jsonl", f"/tmp/sel183/instr4/{stem}.tests.jsonl"))
K = ["in-process", "git", "python: git hook", "python: seldon CLI child", "python: other",
     "python: -c (stub's graph walk etc.)"]
print("| file | tests | wall s | probe (`tool-gate`) s | git s (calls) | hooks s | other children s | in-process s | of it Neo4j s |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
tot = {"n": 0, "w": 0.0, "probe": 0.0, "git": 0.0, "gitn": 0, "hook": 0.0, "other": 0.0, "inp": 0.0, "neo": 0.0}
for stem, proc, tests in RUNS:
    out = f"/tmp/sel183/{stem}.attr.json"
    try:
        subprocess.run([sys.executable, "/tmp/sel183/analyse_files.py", proc, tests, out], check=True,
                       capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"| {stem} | not run ({type(e).__name__}) |")
        continue
    a = json.load(open(out))
    t, c = a["totals"], a["counts"]
    n = len(a["tests"])
    # the CLI-child class is `dispatch tool-gate` in every run (checked with argv_breakdown.py)
    row = {"n": n, "w": t["wall"], "probe": t.get(K[3], 0.0), "git": t.get("git", 0.0), "gitn": c.get("git", 0),
           "hook": t.get(K[2], 0.0), "other": t.get(K[4], 0.0) + t.get(K[5], 0.0), "inp": t.get("in-process", 0.0),
           "neo": t.get("neo4j (in-process, part of in-process)", 0.0)}
    for k in tot:
        tot[k] += row[k]
    w = row["w"]
    print(f"| `{stem}` | {n} | {w:.0f} | {row['probe']:.0f} ({row['probe']/w:.0%}) | {row['git']:.0f} ({row['gitn']}) "
          f"({row['git']/w:.0%}) | {row['hook']:.0f} ({row['hook']/w:.0%}) | {row['other']:.0f} | "
          f"{row['inp']:.0f} ({row['inp']/w:.0%}) | {row['neo']:.1f} |")
w = tot["w"]
print(f"| **all five** | {tot['n']} | {w:.0f} | {tot['probe']:.0f} ({tot['probe']/w:.0%}) | {tot['git']:.0f} "
      f"({tot['gitn']}) ({tot['git']/w:.0%}) | {tot['hook']:.0f} ({tot['hook']/w:.0%}) | {tot['other']:.0f} | "
      f"{tot['inp']:.0f} ({tot['inp']/w:.0%}) | {tot['neo']:.1f} |")
