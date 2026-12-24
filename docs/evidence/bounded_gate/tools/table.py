"""Summarise predict.py's or replay.py's rows: python table.py <scratch> <suffix: predict|replay>."""
import glob
import json
import statistics as st
import sys

scratch, suffix = sys.argv[1], sys.argv[2]
for repo in ("seldon", "factory", "critical-thinking-ai", "squiddy"):
    R = [json.loads(x) for f in sorted(glob.glob(f"{scratch}/{repo}_[0-9]*.{suffix}.jsonl")) for x in open(f)]
    if not R:
        continue
    red = [x for x in R if x["outcome"] != "pass"]
    print(f"\n## {repo}: {len(R)} gates, measured median {st.median(x['secs'] for x in R):.0f} s, longest "
          f"{max(x['secs'] for x in R):.0f} s, {sum(x['secs'] for x in R) / 3600:.1f} h; red {len(red)}, "
          f"red naming a file {sum(bool(x['failed']) for x in red)}")
    for B in sorted({k for x in R for k in x if k[0] == "b" and k[1:].isdigit()}, key=lambda k: int(k[1:])):
        w = [x[B]["wall"] for x in R if x[B]["wall"] is not None]
        print(f"  {B}: planned test-s median {st.median(x[B]['planned_s'] for x in R):.0f} max "
              f"{max(x[B]['planned_s'] for x in R):.0f}; wall median {st.median(w):.0f} max {max(w):.0f}, total "
              f"{sum(w) / 3600:.1f} h (n={len(w)}); files median {st.median(x[B]['files'] for x in R):.0f}; reds with a "
              f"failing file planned {sum(bool(x[B]['caught']) for x in red)}")
    if "-v" in sys.argv:
        for x in red:
            print("   ", x["at"], [f.split("/")[-1][:48] for f in x["failed"]][:4], len(x["failed"]), "caught",
                  {B: len(x[B]["caught"]) for B in x if B[0] == "b" and B[1:].isdigit()})
