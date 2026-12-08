"""SEL-184 step 4: before and after, per file, from SEL-183's raw instrumented logs (before) and this task's (after),
both attributed by SEL-183's own `analyse_files.py`; and the three plain runs of `test_dispatch_launch.py` from JUnit.

Usage: python report.py <worktree> <before dir (SEL-183's /tmp/sel183)> <after dir (/tmp/sel184/after)>
Prints markdown.
"""
import json
import os
import statistics
import subprocess
import sys
import xml.etree.ElementTree as ET

tree, before, after = sys.argv[1:4]
ANALYSE = os.path.join(tree, "docs/evidence/sel183/tools/analyse_files.py")
STEMS = ("test_dispatch_launch", "test_dispatch_parallel", "test_sel054_identity_and_controls",
         "test_sel098_kept_hold", "test_sel024_gate_record")
PROBE = "python: seldon CLI child"     # analyse_files.py's class for `dispatch tool-gate` children


def logs(root, stem, side):
    if side == "before" and stem == "test_dispatch_launch":
        return f"{root}/proc.jsonl", f"{root}/tests.jsonl"
    d = f"{root}/instr4" if side == "before" else root
    return f"{d}/{stem}.proc.jsonl", f"{d}/{stem}.tests.jsonl"


def attr(root, stem, side):
    proc, tests = logs(root, stem, side)
    out = f"{after}/{stem}.{side}.attr.json"
    subprocess.run([sys.executable, ANALYSE, proc, tests, out], check=True, capture_output=True)
    a = json.load(open(out))
    procs = [json.loads(x) for x in open(proc)]
    gates = sum(1 for p in procs if p["kind"] == "python" and "tool-gate" in " ".join(p["argv"]))
    pythons = sum(1 for p in procs if p["kind"] == "python")
    gits = sum(1 for p in procs if p["kind"] == "git")
    return a, gates, pythons, gits


print("## Per file: one instrumented serial run each, before (SEL-183) and after (SEL-184)\n")
print("| file | tests | wall s before | wall s after | probe s before | probe s after | probe share after | "
      "`tool-gate` children before | after | all Python children before | after | git calls before | after | "
      "non-probe s before | after |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
tot = {k: 0.0 for k in ("wb", "wa", "pb", "pa", "gb", "ga", "yb", "ya", "cb", "ca")}
for stem in STEMS:
    b, gb, yb, cb = attr(before, stem, "before")
    a, ga, ya, ca = attr(after, stem, "after")
    wb, wa = b["totals"]["wall"], a["totals"]["wall"]
    pb, pa = b["totals"].get(PROBE, 0.0), a["totals"].get(PROBE, 0.0)
    for k, v in zip(tot, (wb, wa, pb, pa, gb, ga, yb, ya, cb, ca)):
        tot[k] += v
    print(f"| `{stem}` | {len(a['tests'])} | {wb:.0f} | {wa:.0f} | {pb:.0f} | {pa:.0f} | {pa / wa:.0%} | {gb} | {ga} | "
          f"{yb} | {ya} | {cb} | {ca} | {wb - pb:.0f} | {wa - pa:.0f} |")
t = tot
print(f"| **all five** | | {t['wb']:.0f} | {t['wa']:.0f} | {t['pb']:.0f} | {t['pa']:.0f} | {t['pa'] / t['wa']:.0%} | "
      f"{t['gb']:.0f} | {t['ga']:.0f} | {t['yb']:.0f} | {t['ya']:.0f} | {t['cb']:.0f} | {t['ca']:.0f} | "
      f"{t['wb'] - t['pb']:.0f} | {t['wa'] - t['pa']:.0f} |")

print("\n## `tests/test_dispatch_launch.py`: three plain serial runs (JUnit test-seconds)\n")
for side, root in (("before", before), ("after", after)):
    runs = []
    for n in (1, 2, 3):
        path = f"{root}/run{n}.xml"
        if os.path.exists(path):
            runs.append({tc.get("name"): float(tc.get("time")) for tc in ET.parse(path).getroot().iter("testcase")})
    tots = [sum(r.values()) for r in runs]
    print(f"- {side}: {', '.join(f'{x:.1f}' for x in tots)} s (mean {statistics.mean(tots):.1f}, median "
          f"{statistics.median(tots):.1f}); {len(runs[0])} tests")
    if side == "before":
        before_runs = runs
    else:
        after_runs = runs

print("\n## Per test, mean of three plain runs (s), and the probe's seconds per test before "
      "(SEL-183's instrumented run)\n")
b_attr = json.load(open(f"{after}/test_dispatch_launch.before.attr.json"))
probe_before = {t["test"]: t["attr"].get(PROBE, 0.0) for t in b_attr["tests"]}
print("| test | before | after | fall | probe s before |")
print("|---|---:|---:|---:|---:|")
names = sorted(before_runs[0], key=lambda k: -statistics.mean(r[k] for r in before_runs))
launching = []
for k in names:
    mb = statistics.mean(r[k] for r in before_runs)
    ma = statistics.mean(r[k] for r in after_runs)
    pb = probe_before.get(k, 0.0)
    if pb > 1.0:
        launching.append((mb, ma, pb))
    print(f"| `{k}` | {mb:.1f} | {ma:.1f} | {mb - ma:.1f} | {pb:.1f} |")
if launching:
    print(f"\nTests that paid the probe before (probe > 1 s): {len(launching)}; mean fall "
          f"{statistics.mean(b - a for b, a, _ in launching):.1f} s (median "
          f"{statistics.median(b - a for b, a, _ in launching):.1f} s); mean probe before "
          f"{statistics.mean(p for _, _, p in launching):.1f} s.")
