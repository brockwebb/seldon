"""SEL-189 step 1: one whole-suite gate's JUnit (one or more files of the same run, e.g. a parallel tier and a serial
tier) summarised: tests, files, test-seconds, the share of seconds held by the costliest 10% of tests, the share held
by the costliest 10% of files, and every file ranked by its seconds.

Usage: python junit_profile.py <repo_dir> <junit.xml> [<junit.xml> ...]
Prints JSON. Reads only.
"""
import collections
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
per_file = collections.defaultdict(lambda: {"tests": 0, "seconds": 0.0, "failed": 0, "skipped": 0})
times = []
for j in sys.argv[2:]:
    for tc in ET.parse(j).getroot().iter("testcase"):
        cls = tc.get("classname", "") or ""
        parts = cls.split(".")
        # classname is tests.test_x[.Class] or tests.sub.test_x[.Class]; take the path up to the test_ module
        idx = next((i for i, p in enumerate(parts) if p.startswith("test_") or p.endswith("_test")), len(parts) - 1)
        rel = "/".join(parts[: idx + 1]) + ".py"
        t = float(tc.get("time", 0) or 0)
        f = per_file[rel]
        f["tests"] += 1
        f["seconds"] += t
        if tc.find("failure") is not None or tc.find("error") is not None:
            f["failed"] += 1
        if tc.find("skipped") is not None:
            f["skipped"] += 1
        times.append(t)
total = sum(times)
times.sort(reverse=True)
k = max(1, round(len(times) * 0.10))
ranked = sorted(per_file.items(), key=lambda kv: -kv[1]["seconds"])
kf = max(1, round(len(ranked) * 0.10))
out = {
    "repo": repo.name, "junits": [Path(j).name for j in sys.argv[2:]],
    "tests": len(times), "files": len(per_file), "test_seconds": round(total, 1),
    "top10pct_tests": k, "top10pct_tests_seconds": round(sum(times[:k]), 1),
    "top10pct_tests_share": round(sum(times[:k]) / total, 3) if total else None,
    "top10pct_files": kf, "top10pct_files_share": round(sum(v["seconds"] for _, v in ranked[:kf]) / total, 3),
    "median_test_s": times[len(times) // 2] if times else None,
    "files_ranked": [{"file": f, "exists": (repo / f).exists(), **{k2: (round(v2, 2) if isinstance(v2, float) else v2)
                                                                   for k2, v2 in v.items()}} for f, v in ranked],
}
print(json.dumps(out, indent=1))
