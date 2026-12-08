"""SEL-187 step 4: before against after, per file, from the two runs' JUnit files.

Prints, per file: tests, outcomes (passed / failed / error / skipped), the sum of the tests' seconds and the file's wall
seconds from `<label>.out`, then every test whose outcome differs between the two sides (the refutation condition
"any test's outcome differs").

Usage: python compare.py <out dir>   (holds before/ and after/ from before_after.py)
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

out = Path(sys.argv[1])


def outcomes(junit: Path) -> dict:
    res = {}
    for tc in ET.parse(junit).getroot().iter("testcase"):
        tags = {c.tag for c in tc}
        state = ("failed" if "failure" in tags else "error" if "error" in tags
                 else "skipped" if "skipped" in tags else "passed")
        res[f"{tc.get('classname')}::{tc.get('name')}"] = (state, float(tc.get("time") or 0))
    return res


def walls(label: str) -> dict:
    text = (out / f"{label}.out").read_text()
    return {m.group(1): (float(m.group(3)), int(m.group(2)), float(m.group(4)))
            for m in re.finditer(r"^\w+ (\S+) rc=(-?\d+) wall=([\d.]+)s load=([\d.]+)", text, re.M)}


wb, wa = walls("before"), walls("after")
diffs = []
print("| file | tests | before: outcomes, test-s, wall s (load) | after: outcomes, test-s, wall s (load) | change |")
print("|---|---:|---|---|---:|")
for stem in wb:
    if not (out / "after" / f"{stem}.xml").exists():
        continue
    b, a = outcomes(out / "before" / f"{stem}.xml"), outcomes(out / "after" / f"{stem}.xml")

    def summary(side):
        counts = {}
        for state, _ in side.values():
            counts[state] = counts.get(state, 0) + 1
        return ", ".join(f"{v} {k}" for k, v in sorted(counts.items())), sum(t for _, t in side.values())
    (sb, tb), (sa, ta) = summary(b), summary(a)
    print(f"| {stem} | {len(a)} | {sb}; {tb:.1f}; {wb[stem][0]:.1f} ({wb[stem][2]:.1f}) | {sa}; {ta:.1f}; "
          f"{wa[stem][0]:.1f} ({wa[stem][2]:.1f}) | {ta - tb:+.1f} s ({(ta - tb) / tb * 100:+.0f} %) |")
    for k in sorted(set(b) | set(a)):
        if b.get(k, ("absent",))[0] != a.get(k, ("absent",))[0]:
            diffs.append(f"{k}: before {b.get(k, ('absent',))[0]}, after {a.get(k, ('absent',))[0]}")
print()
print(f"tests whose outcome differs: {len(diffs)}")
for d in diffs:
    print(" -", d)
