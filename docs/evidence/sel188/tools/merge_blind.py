"""SEL-188R Part A: merge the blind readings (sample + full re-class) into one row per test function, and list where
they differ from the first pass (class, or whether some claim needs a pass or a real adapter).

A sampled function's class is its sampled ids' class when they agree; otherwise every distinct reading is kept and the
function goes to adjudication.

Usage: python merge_blind.py <chunk_dir> <data_dir> > blind_merged.json
"""
import collections
import csv
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import first_pass as F  # noqa: E402

WHOLE = {"W", "W-adapter"}


def also_of(cell):
    return sorted({x.strip() for x in (cell or "").replace("+", ",").split(",") if x.strip() in
                   {"R1", "R2", "W", "W-adapter", "unknown"}})


chunk_dir, data_dir = sys.argv[1:3]
fp = F.parse(chunk_dir)
funcs = collections.OrderedDict()
for path in sorted(glob.glob(os.path.join(data_dir, "blind_chunk_*.tsv"))):
    for b in csv.DictReader(open(path), delimiter="\t"):
        key = F.function_of(b["test_id"])
        funcs.setdefault(key, {"source": "sample", "readings": []})["readings"].append(
            {"ids": [b["test_id"]], "class": b["class"].strip(), "also": also_of(b["also"]),
             "rule": b["rule_function"], "line": b["file_line"], "stage": b["stage"], "evidence": b["evidence"]})
for path in sorted(glob.glob(os.path.join(data_dir, "full_group_*.tsv"))):
    for b in csv.DictReader(open(path), delimiter="\t"):
        key = F.function_of(b["function_id"])
        funcs.setdefault(key, {"source": "full", "readings": []})["readings"].append(
            {"ids": ["*"], "class": b["class"].strip(), "also": also_of(b["also"]), "rule": b["rule_function"],
             "line": b["file_line"], "stage": b["stage"], "evidence": b["evidence"], "params": b.get("params") or ""})

out = []
for (f, fn), v in funcs.items():
    distinct = {(r["class"], tuple(r["also"])) for r in v["readings"]}
    first = fp.get((f, fn))
    row = {"file": f, "function": fn, "source": v["source"], "readings": v["readings"],
           "blind_consistent": len(distinct) == 1}
    r0 = v["readings"][0]
    b_pass = any(r["class"] in WHOLE or set(r["also"]) & WHOLE for r in v["readings"])
    if first:
        f_pass = first["class"] in WHOLE or bool(set(first["also"]) & WHOLE)
        row["first"] = first
        row["agree_class"] = len(distinct) == 1 and r0["class"] == first["class"]
        row["agree_pass"] = len(distinct) == 1 and b_pass == f_pass
    else:
        row["first"] = None
        row["agree_class"] = row["agree_pass"] = False
    row["to_adjudicate"] = not (row["agree_class"] and row["agree_pass"])
    out.append(row)
json.dump(out, sys.stdout, indent=1)
