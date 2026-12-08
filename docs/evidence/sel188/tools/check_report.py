"""SEL-188R Part A: the numbers of first_pass_check.md.

1. Sample agreement (blind sample vs first pass), per chunk and per class: from compare.json.
2. First-pass accuracy against the final class (after adjudication), on the same sample and on every test.
3. Function-level agreement of the full blind re-class with the first pass, and the adjudicators' verdicts per chunk.

Usage: python check_report.py <data_dir> <chunk_dir> > check_report.json
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import first_pass as F  # noqa: E402

WHOLE = {"W", "W-adapter"}
data_dir, chunk_dir = sys.argv[1:3]
cmp_ = json.load(open(os.path.join(data_dir, "compare.json")))
rows = {r["id"]: r for r in json.load(open(os.path.join(data_dir, "all.json")))}
merged = json.load(open(os.path.join(data_dir, "blind_merged.json")))
fp = F.parse(chunk_dir)
tests = json.load(open(os.path.join(data_dir, "tests.json")))["tests"]
chunk_of = {t["id"]: t["origin"] for t in tests}
out = {"sample": {k: cmp_[k] for k in ("total", "per_chunk", "per_class")}}

# 2. first pass vs final, on the sample and on all tests of the chunks
for scope, ids in (("sample", [r["test_id"][len("tests/"):] for r in cmp_["rows"]]),
                   ("all", [t["id"] for t in tests if t["origin"].startswith("chunk_")])):
    agg = collections.defaultdict(lambda: collections.Counter())
    for i in ids:
        f = fp.get(F.function_of("tests/" + i))
        fin = rows[i]
        ch = chunk_of[i]
        a = agg[ch]
        a["n"] += 1
        if f is None:
            a["no_first_row"] += 1
            continue
        a["class_right"] += f["class"] == fin["cls"]
        f_pass = f["class"] in WHOLE or bool(set(f["also"]) & WHOLE)
        a["pass_right"] += f_pass == fin["needs_pass"]
        a["move_right"] += (not f_pass and f["class"] in ("R1", "R2")) == fin["moves"]
    tot = collections.Counter()
    for a in agg.values():
        tot.update(a)
    agg["total"] = tot
    out[f"first_vs_final_{scope}"] = {k: dict(v, class_share=round(v["class_right"] / v["n"], 3),
                                              pass_share=round(v["pass_right"] / v["n"], 3),
                                              move_share=round(v["move_right"] / v["n"], 3))
                                      for k, v in sorted(agg.items())}

# 3. function level
fl = collections.defaultdict(collections.Counter)
for m in merged:
    ch = m["first"]["chunk"] if m["first"] else "none"
    fl[ch]["functions"] += 1
    fl[ch]["agree_class"] += m["agree_class"]
    fl[ch]["agree_both"] += m["agree_class"] and m["agree_pass"]
    fl[ch]["adjudicated"] += m["to_adjudicate"]
verdicts = collections.defaultdict(collections.Counter)
for r in rows.values():
    if r["basis"].startswith("adjudicated:"):
        verdicts[chunk_of[r["id"]]][r["basis"].split(":")[1]] += 1
out["function_level"] = {k: dict(v) for k, v in sorted(fl.items())}
out["adjudication_verdicts_tests_by_chunk"] = {k: dict(v) for k, v in sorted(verdicts.items())}
out["sample_disagreements"] = [
    {"test": r["test_id"], "first": r.get("first_cell"), "blind": r["blind_class"] + (
        " + " + ",".join(r["blind_also"]) if r["blind_also"] else ""),
     "final": rows[r["test_id"][len("tests/"):]]["cls"] + (
        " + " + ",".join(rows[r["test_id"][len("tests/"):]]["also"]) if rows[r["test_id"][len("tests/"):]]["also"] else ""),
     "basis": rows[r["test_id"][len("tests/"):]]["basis"], "chunk": r["chunk"]}
    for r in cmp_["rows"] if not r["agree_class"]]
json.dump(out, sys.stdout, indent=1)
