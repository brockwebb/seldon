"""SEL-169 Part A step 3, the stop condition's question: when a code change selects most of the suite, which changed
functions cause it. For each code merge in replay.json, the changed functions with the test files and test-seconds
each selects alone; then, over all merges, the functions that most often carry a merge past half the suite.

Usage: python replay_diag.py <tree> <checkpoint.jsonl> <junit.xml> <replay.json> <out.json>
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reach_index as RI  # noqa: E402
import replay as RP  # noqa: E402

tree, ckpt, junit, rp, out = (Path(a) for a in sys.argv[1:6])
table = RI.load_table(ckpt)
per, _, _ = RP.junit_seconds(junit)
total = sum(per.values())
data = json.loads(rp.read_text())
heavy = Counter()
heavy_secs = {}
rows = []
for m in data["merges"]:
    if not m["code"] or m["c_full"]:
        continue
    changed = [p for p in RI.git(tree, "diff", "--name-only", "--no-renames", m["base"], m["commit"]).splitlines()
               if p.endswith(".py") and p in table["files"] and "/test_" not in p]
    funcs = []
    for p in changed:
        quals, _ = RI.changed_quals(tree, m["base"], m["commit"], p)
        for q in quals - {"<module>"}:
            sel = table["by_func"].get((p, q), set())
            secs = sum(per.get(f, 0.0) for f in sel)
            funcs.append((round(secs / total, 3), len(sel), f"{p}:{q}"))
    funcs.sort(reverse=True)
    if m["c_share_seconds"] > 0.5:
        for share, n, name in funcs:
            if share > 0.5:
                heavy[name] += 1
                heavy_secs[name] = share
    rows.append({"branch": m["branch"], "c_share": m["c_share_seconds"], "changed_functions": len(funcs),
                 "over_half_alone": sum(1 for f in funcs if f[0] > 0.5), "top": funcs[:5]})
json.dump({"merges": rows, "heavy": heavy.most_common()}, out.open("w"), indent=1)
over = [r for r in rows if r["c_share"] > 0.5]
print(f"{len(rows)} non-full code merges; {len(over)} select more than half the test-seconds; of those, "
      f"{sum(1 for r in over if r['over_half_alone'])} have at least one changed function that alone selects more "
      f"than half")
for name, c in heavy.most_common(20):
    print(c, heavy_secs[name], name)
