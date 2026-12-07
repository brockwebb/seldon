"""SEL-183: Python child processes of an instrumented run, grouped by their first argv words, with seconds."""
import collections
import json
import sys

P = [json.loads(x) for x in open(sys.argv[1])]
first = min(p["t0"] for p in P)
c, s = collections.Counter(), collections.defaultdict(float)
for p in P:
    if p["kind"] != "python":
        continue
    a = p["argv"]
    key = " ".join(x.split("/")[-1] for x in a[:3])[:90]
    if "pytest" in key:
        continue
    c[key] += 1
    s[key] += p["t1"] - p["t0"]
for k, v in c.most_common(12):
    print(f"{v:5d} {s[k]:8.1f} s  {k}")
