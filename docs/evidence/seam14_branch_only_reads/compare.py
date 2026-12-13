"""SEL-245 Part B step 4: compare base/ and branch/: every test's outcome, each file's JUnit seconds, and its
`git status` calls (all, and discarded by a branch-only site) from count_plugin.py.

SEL-243's compare.py plus the counts. Run from anywhere: `python compare.py`. Prints markdown. The share sample
(`share.*`) is a mixed six-worker run, compared as one row. The seam's own test file exists only on the branch side
(its base run is `red.txt`), so it is listed as new, not compared.
"""
from __future__ import annotations

import json
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = "test_seam14_branch_only_sites_read_the_branch_alone"


def read(side: str) -> dict:
    """{stem: {label: ({test: outcome}, seconds, status_n, discarded_n, status_s, discarded_s)}}"""
    out: dict = defaultdict(dict)
    for f in sorted((HERE / side).glob("*.junit.xml")):
        stem, label = f.name.split(".")[:2]
        tests, secs = {}, 0.0
        for tc in ET.parse(f).getroot().iter("testcase"):
            outcome = "passed"
            for tag in ("failure", "error", "skipped"):
                if tc.find(tag) is not None:
                    outcome = tag
            tests[f"{tc.get('classname')}::{tc.get('name')}"] = outcome
            secs += float(tc.get("time", 0))
        if stem == "share":
            label, count = "run1", HERE / side / "share.count.jsonl"
        else:
            count = f.with_name(f.name.replace(".junit.xml", ".count.jsonl"))
        n = {"status": [0, 0.0], "discarded": [0, 0.0]}
        for line in count.read_text().splitlines() if count.exists() else []:
            st = json.loads(line)["stats"]
            for k in n:
                n[k][0] += st.get(k, {}).get("n", 0)
                n[k][1] += st.get(k, {}).get("s", 0.0)
        out[stem][label] = (tests, secs, n["status"][0], n["discarded"][0], n["status"][1], n["discarded"][1])
    return out


def med(runs: dict, i: int) -> float:
    return statistics.median(r[i] for r in runs.values()) if runs else float("nan")


def main() -> None:
    base, branch = read("base"), read("branch")
    print("| file | runs base/branch | tests | base test-s (median) | branch test-s | change s | status calls "
          "base -> branch | discarded base -> branch | discarded s base -> branch | outcomes differing |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    tb = tr = 0.0
    ndiff = ncompared = 0
    for stem in sorted(set(base) | set(branch)):
        b, r = base.get(stem, {}), branch.get(stem, {})
        if stem == NEW:
            run = next(iter(r.values()))
            print(f"| {stem} (new) | 0/{len(r)} | {len(run[0])} | - | {run[1]:.2f} | +{run[1]:.2f} | - -> {run[2]} | "
                  f"- -> {run[3]} | - | new: {sorted(set(run[0].values()))} |")
            continue
        diffs = []
        for label in sorted(set(b) & set(r)):
            for test in sorted(set(b[label][0]) | set(r[label][0])):
                ob, orr = b[label][0].get(test, "absent"), r[label][0].get(test, "absent")
                ncompared += 1
                if ob != orr:
                    diffs.append(f"{label} {test}: {ob} -> {orr}")
        ndiff += len(diffs)
        bs, rs = med(b, 1), med(r, 1)
        if stem != "share":
            tb += bs
            tr += rs
        ntests = len(next(iter(r.values()))[0]) if r else 0
        print(f"| {stem} | {len(b)}/{len(r)} | {ntests} | {bs:.2f} | {rs:.2f} | {rs - bs:+.2f} | "
              f"{med(b, 2):.0f} -> {med(r, 2):.0f} | {med(b, 3):.0f} -> {med(r, 3):.0f} | "
              f"{med(b, 5):.2f} -> {med(r, 5):.2f} | {len(diffs)}{': ' + '; '.join(diffs) if diffs else ''} |")
    print(f"| **files alone, all** | | | {tb:.2f} | {tr:.2f} | {tr - tb:+.2f} | | | | |")
    print(f"\nOutcomes compared: {ncompared}; differing: {ndiff}.")


if __name__ == "__main__":
    main()
