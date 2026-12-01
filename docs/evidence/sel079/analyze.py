"""SEL-079: read a runner out_dir; per run and per task, the merge attempts' outcomes and where the time went.

usage: python analyze.py <out_dir> [--per-run]
From each run's supervisor logs (instrumented `T <epoch> <pid> <label>` lines) and timing file.
"""
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

out = Path(sys.argv[1])
per_run = "--per-run" in sys.argv
T = re.compile(r"^T (\d+\.\d+) (\d+) (.*)$")
summary = {}
for ln in (out / "summary.txt").read_text().splitlines():
    m = re.match(r"run (\d+) rc=(\d+) secs=([\d.]+) load1=([\d.]+)", ln)
    if m:
        summary[int(m.group(1))] = (int(m.group(2)), float(m.group(3)), float(m.group(4)))
outcomes = Counter()
steps = defaultdict(list)
settle = []
timeouts = []
for i in sorted(summary):
    tf = out / f"timing_{i}.txt"
    tlines = tf.read_text().splitlines() if tf.exists() else []
    for tl in tlines:
        m = re.search(r"settled ([\d.]+)$", tl)
        if m:
            settle.append(float(m.group(1)))
        if "TIMEOUT" in tl:
            timeouts.append((i, tl.split("TIMEOUT", 1)[1].strip()))
    for sup in sorted((out / f"bt_{i}").glob("*0/proj/logs/dispatch/*.supervisor.log")):
        test = sup.parents[3].name
        task = sup.name.split(".")[0]
        marks = []
        for ln in sup.read_text().splitlines():
            m = T.match(ln)
            if m:
                marks.append((float(m.group(1)), m.group(3)))
        attempts = [lab for _, lab in marks if re.match(r"attempt \d+: (main_kept_moving|ff_refused)", lab)]
        merged = [ln for ln in sup.read_text().splitlines() if ln.startswith("merged ")]
        key = f"{test[:28]}/{task}"
        res = [a.split(":")[1].split()[0] for a in attempts] + (["merged"] if merged else ["NOT_MERGED"])
        outcomes[(key, " > ".join(res))] += 1
        # durations between consecutive labels of interest
        d = dict()
        for (t0, l0), (t1, l1) in zip(marks, marks[1:]):
            if l0.endswith("lease wanted") and ("held" in l1):
                steps[f"{task} lease wait"].append(t1 - t0)
            if l0 == "record start":
                steps[f"{task} record commit"].append(t1 - t0)
            if l0 == "record done, push start":
                steps[f"{task} push"].append(t1 - t0)
            if l0.endswith("held") and ("finish_merged start" in l1 or "attempt" in l1):
                steps[f"{task} journal commit .. ff"].append(t1 - t0)
            if l0 == "sweep":
                steps[f"{task} sweep"].append(t1 - t0)
        rel = [t for t, l in marks if l == "worktree lease released"]
        first = [t for t, l in marks if l.endswith("lease wanted")]
        if rel and first:
            steps[f"{task} first lease wanted -> worktree lease released"].append(rel[0] - first[0])
        if per_run:
            print(f"run {i} rc={summary[i][0]} {key}: {' > '.join(res)}")
print(f"runs {len(summary)}, failed {sum(1 for v in summary.values() if v[0])}, "
      f"load1 {min(v[2] for v in summary.values()):.0f}-{max(v[2] for v in summary.values()):.0f}")
if settle:
    print(f"settle (passing waits) n={len(settle)} median {statistics.median(settle):.1f} max {max(settle):.1f}")
for i, t in timeouts:
    print(f"run {i} TIMEOUT {t}")
for (k, o), n in sorted(outcomes.items()):
    print(f"{k}: {o}: {n}")
for k, v in sorted(steps.items()):
    print(f"{k}: n={len(v)} median {statistics.median(v):.1f} max {max(v):.1f} s")
