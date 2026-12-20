"""SEL-268: do the 4 units in squiddy's current committed table hold kitpass.py::_group_rss and ::count_outcomes?"""
import gzip
import json
from pathlib import Path

d = json.load(gzip.open(Path.home() / "GitHub/squiddy/state/reach_table.json.gz", "rt"))
UNITS = ["tests/test_sq010_disk_budget.py", "tests/test_sq015_completion_is_a_verifying_trace.py",
         "tests/test_sq092_lock.py", "tests/test_sq141_one_order_per_merge.py"]
for u in UNITS:
    r = d["units"].get(u)
    q = (r or {}).get("reach", {}).get("squiddy/kitpass.py", [])
    print(u, "seconds", (r or {}).get("seconds"), "_group_rss" in q, "count_outcomes" in q)
others = sorted(u for u, r in d["units"].items() if "_group_rss" in r.get("reach", {}).get("squiddy/kitpass.py", []))
print("units reaching _group_rss now:", others)
