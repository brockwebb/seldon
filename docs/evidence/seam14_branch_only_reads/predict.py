"""SEL-245 Part A step 4: the predicted saving, from this directory's base/ data and SEL-242's recorded figures only.

Usage: python predict.py   (from anywhere). Prints markdown.

Method (SEL-242's candidates.py, SEL-184's suite estimate): the saving in gate test-seconds is the share of test time
the discarded `git status` takes in the eleven whole-pass files at six workers, times the gate seconds a change to the
pass reaches (`_dispatch_once`: 6,344 s, SEL-242 reach_shares.txt). SEL-242 estimated the status seconds as a part of
`tree_state`'s time; here count_plugin.py times them directly. The share's denominator is the JUnit testcase time
(setup + call + teardown), which is what the gate's 6,344 s counts. The bounds are SEL-242's per-file extremes
(1.38 % and 4.42 % of call time), rescaled by this run's measured-to-estimated factor on the same files.
"""
import json
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REACH_S = 6344.0                      # SEL-242 reach_shares.txt: a change to _dispatch_once
SEL242_SUM = (26.24, 1124.8)          # SEL-242 candidates.md: estimated status seconds, call seconds, same 11 files
SEL242_EXTREMES = (0.0138, 0.0442)    # SEL-242 candidates.md: per-file range of that share
BOUND = 50.0                          # the plan's item 14 refutation bound, gate test-seconds


def counts(path):
    tot = {"status": [0, 0.0], "discarded": [0, 0.0]}
    for line in path.read_text().splitlines():
        st = json.loads(line)["stats"]
        for k in tot:
            tot[k][0] += st.get(k, {}).get("n", 0)
            tot[k][1] += st.get(k, {}).get("s", 0.0)
    return tot


def junit_s(path):
    return sum(float(tc.get("time", 0)) for tc in ET.parse(path).getroot().iter("testcase"))


base = HERE / "base"
share = counts(base / "share.count.jsonl")
share_s = junit_s(base / "share.junit.xml")
d_n, d_s = share["discarded"]
ratio = d_s / share_s
factor = (d_s / SEL242_SUM[0]) / (share_s / SEL242_SUM[1])
lo, hi = SEL242_EXTREMES[0] * factor, SEL242_EXTREMES[1] * factor
print(f"- share sample (11 files, -n 6): {d_n} discarded status calls, {d_s:.2f} s of {share_s:.2f} test-s = "
      f"{ratio:.2%}; all status calls {share['status'][0]} ({share['status'][1]:.2f} s)")
print(f"- rescale of SEL-242's per-file extremes: x{factor:.3f} -> {lo:.2%} to {hi:.2%}")
print(f"- **predicted saving: {ratio * REACH_S:.0f} gate test-seconds ({lo * REACH_S:.0f} to {hi * REACH_S:.0f})**; "
      f"bound {BOUND:.0f}: {'REFUTED' if ratio * REACH_S < BOUND else 'not refuted'}")
runs = sorted(base.glob("test_dispatch_launch.run*.count.jsonl"))
alone = [counts(p) for p in runs]
secs = [junit_s(p.with_name(p.name.replace(".count.jsonl", ".junit.xml"))) for p in runs]
ds = [a["discarded"][1] for a in alone]
print(f"- test_dispatch_launch.py alone, three runs: {', '.join(f'{s:.2f}' for s in secs)} test-s "
      f"(median {statistics.median(secs):.2f}); status calls {[a['status'][0] for a in alone]}, discarded "
      f"{[a['discarded'][0] for a in alone]}, discarded seconds {', '.join(f'{x:.2f}' for x in ds)} "
      f"(median {statistics.median(ds):.2f}, {1000 * statistics.median(ds) / alone[0]['discarded'][0]:.1f} ms a call)")
