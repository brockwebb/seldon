"""SEL-192: base (A) against branch (B) from ab_files.py's JUnit files: per file, the tests' summed seconds on each
side, and every test whose outcome differs. Usage: python compare_ab.py <ab out dir>
"""
import glob
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1]


def read(path):
    res = {}
    for tc in ET.parse(path).getroot().iter("testcase"):
        kids = {c.tag for c in tc}
        outcome = ("failed" if "failure" in kids else "error" if "error" in kids else
                   "skipped" if "skipped" in kids else "passed")
        res[f"{tc.get('classname')}::{tc.get('name')}"] = (outcome, float(tc.get("time") or 0))
    return res


rows, diffs, ta, tb, na = [], [], 0.0, 0.0, 0
for pa in sorted(glob.glob(f"{out}/plain_A/*.junit.xml")):
    stem = os.path.basename(pa)[: -len(".junit.xml")]
    pb = f"{out}/plain_B/{stem}.junit.xml"
    a, b = read(pa), read(pb)
    sa, sb = sum(v[1] for v in a.values()), sum(v[1] for v in b.values())
    ta, tb, na = ta + sa, tb + sb, na + len(a)
    for k in sorted(set(a) | set(b)):
        if a.get(k, ("absent",))[0] != b.get(k, ("absent",))[0]:
            diffs.append(f"{k}: A {a.get(k, ('absent',))[0]}, B {b.get(k, ('absent',))[0]}")
    outcomes = sorted({v[0] for v in a.values()} | {v[0] for v in b.values()})
    rows.append(f"| `{stem}` | {len(a)} / {len(b)} | {sa:.1f} | {sb:.1f} | {sa - sb:+.1f} "
                f"| {100 * (sa - sb) / sa:+.1f} % | {', '.join(outcomes)} |")
print("| file | tests A / B | A s | B s | A - B s | saving | outcomes seen |")
print("|---|---:|---:|---:|---:|---:|---|")
print("\n".join(rows))
print(f"| **all** | {na} | {ta:.1f} | {tb:.1f} | {ta - tb:+.1f} | {100 * (ta - tb) / ta:+.1f} % | |")
print()
print(f"tests whose outcome differs between A and B: {len(diffs)}")
for d in diffs:
    print(f"- {d}")
