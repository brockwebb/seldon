"""SEL-187 step 5: each seed's catchers by file, and S21's catchers against SEL-184's 39 by name (ADDENDUM 01 section 3).

Usage: python seeds_summary.py <this run's seeds_report.json> <SEL-184's seeds_report.json>
"""
import collections
import json
import sys

now, sel184 = (json.load(open(p)) for p in sys.argv[1:3])
for sid, r in now.items():
    failing = r["failing"]
    named = {k for k, v in failing.items() if v.startswith("SEL169_SEED_")}
    by_file = collections.Counter(k.split("::")[0].rsplit(".", 1)[-1] for k in named)
    print(f"## {sid}: rc {r['rc']}, {len(failing)} failing, {len(named)} naming the seed")
    for f, n in sorted(by_file.items()):
        print(f"- {f}: {n}")
    others = sorted(k for k in failing if k not in named)
    if others:
        print(f"- failing without naming the seed: {len(others)}")
        for k in others:
            print(f"  - {k}: {failing[k]}")
    print()
was = {k for k, v in sel184["S21"]["failing"].items() if v.startswith("SEL169_SEED_")}
now21 = {k for k, v in now["S21"]["failing"].items() if v.startswith("SEL169_SEED_")}
print(f"## S21 against SEL-184: {len(was)} then, {len(now21)} now, {len(was & now21)} in both")
for k in sorted(was - now21):
    print(f"- left: {k}")
print(f"- new: {len(now21 - was)}")
