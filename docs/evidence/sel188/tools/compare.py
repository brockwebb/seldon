"""SEL-188R Part A step 1: compare the blind sample check with the first pass.

Two measures, per chunk and per class:
- class agreement: the first pass's class (its first-named, cheapest claim) equals the blind class;
- pass agreement: both say, or both deny, that some claim of the test needs a pass or a real adapter (W or W-adapter
  as class or in `also`). This is the measure that decides whether a test can leave the scaffold.

Usage: python compare.py <chunk_dir> <data_dir> > compare.json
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

chunk_dir, data_dir = sys.argv[1:3]
fp = F.parse(chunk_dir)
out = {"rows": [], "per_chunk": {}, "per_class": {}}
for path in sorted(glob.glob(os.path.join(data_dir, "blind_chunk_*.tsv"))):
    chunk = os.path.basename(path)[len("blind_"):-len(".tsv")]
    for b in csv.DictReader(open(path), delimiter="\t"):
        key = F.function_of(b["test_id"])
        f = fp.get(key)
        b_also = [x.strip() for x in (b["also"] or "").split(",") if x.strip()]
        row = {"chunk": chunk, "test_id": b["test_id"], "blind_class": b["class"].strip(), "blind_also": b_also,
               "blind_rule": b["rule_function"], "blind_line": b["file_line"], "blind_stage": b["stage"],
               "blind_evidence": b["evidence"]}
        if f is None:
            row.update(first_class=None, agree_class=False, agree_pass=False)
        else:
            fp_pass = f["class"] in WHOLE or any(a in WHOLE for a in f["also"])
            b_pass = row["blind_class"] in WHOLE or any(a in WHOLE for a in b_also)
            row.update(first_class=f["class"], first_also=f["also"], first_cell=f["class_cell"],
                       first_rule=f["rule"], first_stage=f["stage"], first_line_in_chunk=f["line"],
                       agree_class=f["class"] == row["blind_class"], agree_pass=fp_pass == b_pass,
                       first_pass_needs_pass=fp_pass, blind_needs_pass=b_pass)
        out["rows"].append(row)

for keyname, keyf in (("per_chunk", lambda r: r["chunk"]), ("per_class", lambda r: r["first_class"] or "none")):
    agg = collections.defaultdict(lambda: {"n": 0, "class_agree": 0, "pass_agree": 0})
    for r in out["rows"]:
        a = agg[keyf(r)]
        a["n"] += 1
        a["class_agree"] += r["agree_class"]
        a["pass_agree"] += r["agree_pass"]
    out[keyname] = {k: dict(v, class_share=round(v["class_agree"] / v["n"], 3),
                            pass_share=round(v["pass_agree"] / v["n"], 3)) for k, v in sorted(agg.items())}
n = len(out["rows"])
out["total"] = {"n": n, "class_agree": sum(r["agree_class"] for r in out["rows"]),
                "pass_agree": sum(r["agree_pass"] for r in out["rows"])}
json.dump(out, sys.stdout, indent=1)
