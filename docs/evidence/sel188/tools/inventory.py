"""SEL-188R: the scaffold test files on disk, their tests as collected, and their seconds in a whole-suite JUnit.

A scaffold file is a test file whose text names `dispatch_scaffold` (SEL-183's rule, `sel183/tools/junit_rank.py`).
Inputs: the worktree, the whole-suite JUnit, the first pass's chunk lists, and a pytest --collect-only -q listing.
Output (JSON, stdout): one entry per test id with file, seconds (None when the JUnit has no such test) and origin.

Usage: python inventory.py <worktree> <junit.xml> <chunk_dir> <collect.txt> > tests.json
"""
import collections
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

SEL183_CLASSED = {  # classification_launch.md and classification_next4.md
    "test_dispatch_launch.py", "test_dispatch_parallel.py", "test_sel054_identity_and_controls.py",
    "test_sel024_gate_record.py", "test_sel098_kept_hold.py",
}

wt, junit, chunk_dir, collect = sys.argv[1:5]

scaffold = sorted(os.path.basename(p) for p in glob.glob(os.path.join(wt, "tests", "**", "test_*.py"), recursive=True)
                  if "dispatch_scaffold" in open(p, errors="replace").read())

chunk_of = {}
for path in sorted(glob.glob(os.path.join(chunk_dir, "chunk_*.txt"))):
    n = int(re.search(r"chunk_(\d+)", path).group(1))
    for line in open(path):
        if line.strip():
            chunk_of[line.split("\t")[0]] = n

secs = {}
for case in ET.parse(junit).getroot().iter("testcase"):
    mod = case.get("classname", "").split(".")
    # classname is tests.test_x or tests.test_x.TestClass
    fname = next((m for m in mod if m.startswith("test_")), None)
    if fname is None:
        continue
    cls = [m for m in mod[mod.index(fname) + 1:]]
    tid = "::".join([f"{fname}.py"] + cls + [case.get("name")])
    secs[tid] = secs.get(tid, 0.0) + float(case.get("time", 0))

collected = []
for line in open(collect):
    line = line.strip()
    if "::" in line and line.startswith("tests/"):
        collected.append(line[len("tests/"):])

rows = []
for tid in collected:
    f = tid.split("::")[0]
    if os.path.basename(f) not in scaffold:
        continue
    base = os.path.basename(f)
    origin = ("sel183" if base in SEL183_CLASSED else f"chunk_{chunk_of[base]}" if base in chunk_of else "missed")
    rows.append({"id": tid, "file": base, "seconds": secs.get(tid), "origin": origin})

per_file = collections.OrderedDict()
for r in rows:
    d = per_file.setdefault(r["file"], {"tests": 0, "in_junit": 0, "seconds": 0.0, "origin": r["origin"]})
    d["tests"] += 1
    if r["seconds"] is not None:
        d["in_junit"] += 1
        d["seconds"] += r["seconds"]
json.dump({"scaffold_files": scaffold, "per_file": per_file, "tests": rows,
           "chunk_files_not_on_disk_as_scaffold": sorted(set(chunk_of) - set(scaffold))}, sys.stdout, indent=1)
