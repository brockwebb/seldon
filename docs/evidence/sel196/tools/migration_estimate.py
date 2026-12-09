"""SEL-196 Part A: where the whole suite ends after all 20 seams, re-estimated from SEL-188R's classification with
what seams 1 to 5 actually delivered.

SEL-188R's `tools/size.py` model, with three inputs replaced by measurements:
1. Seam 2 is a lump of 240 to 750 test-s (SEL-187's RESULT), not 1.09 to 1.22 s off every staying test.
2. Seam 3 is 39 to 58 test-s (SEL-192's RESULT), which SEL-188R did not count.
3. A two-claim test gives up its pass with probability p, the kept-to-retired ratio actually seen. Seams 4 and 5
   decided 8 two-claim tests and retired 2 (SEL-193, SEL-195). p = 2/8, bounded by its 95 % Wilson interval.
And one correction SEL-195 found: a whole-pass test SEL-188R classed "moves" can be the only carrier of a wiring
claim. Seam 5 had two such tests, and one stayed. The pessimistic bound keeps half of the "moves" seconds held by
tests over 0.5 s.

Every row's seconds are SEL-186's (the newest whole-suite JUnit, seam 1 landed).

Usage: python migration_estimate.py <sel188 data dir> <SEL-186 junit.xml> [<retired> <decided>]
The optional pair replaces 2 and 8 (after seam 6: 4 and 12).
"""
import collections
import json
import math
import os
import sys
import xml.etree.ElementTree as ET

RULE_S = 0.05                      # SEL-183's trial, as SEL-188R used it
SEAM2 = (240.0, 750.0)             # SEL-187 RESULT, whole-suite estimate
SEAM3 = (39.0, 58.0)               # SEL-192 RESULT
RETIRED, DECIDED = 2, 8            # seams 4 and 5: 1 of 4 retired each
Z = 1.96


def wilson(k, n):
    p = k / n
    d = 1 + Z * Z / n
    c = p + Z * Z / (2 * n)
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    return (c - h) / d, (c + h) / d


data_dir, junit = sys.argv[1:3]
if len(sys.argv) > 4:
    RETIRED, DECIDED = int(sys.argv[3]), int(sys.argv[4])
rows = json.load(open(os.path.join(data_dir, "all.json")))
root = ET.parse(junit).getroot()
suite = root.find("testsuite") if root.tag == "testsuites" else root
file_secs = collections.defaultdict(float)
for tc in root.iter("testcase"):
    stem = next((p for p in tc.get("classname", "").split(".") if p.startswith("test_")), None)
    if stem:
        file_secs[f"tests/{stem}.py"] += float(tc.get("time") or 0)
total_now = sum(file_secs.values())
parallel = total_now / float(suite.get("time"))
scaffold_files = {"tests/" + r["file"] for r in rows}
nonscaffold = sum(s for f, s in file_secs.items() if f not in scaffold_files)

moves = [r for r in rows if r["moves"]]
two_claim = [r for r in rows if not r["moves"] and r["cls"] in ("R1", "R2")]
wiring = [r for r in rows if not r["moves"] and r["cls"] not in ("R1", "R2")]
s = lambda rs: sum(r["seconds"] or 0.0 for r in rs)
moves_big = [r for r in moves if (r["seconds"] or 0) >= 0.5]

print(f"suite now (SEL-186): {total_now:.0f} test-s, {total_now / parallel / 60:.1f} min at {parallel:.2f}")
print(f"non-scaffold {nonscaffold:.0f}; moves {len(moves)} / {s(moves):.0f} s (of which >=0.5 s: {len(moves_big)} / "
      f"{s(moves_big):.0f} s); two-claim {len(two_claim)} / {s(two_claim):.0f} s; wiring+adapter {len(wiring)} / "
      f"{s(wiring):.0f} s")
p_lo, p_hi = wilson(RETIRED, DECIDED)
p = RETIRED / DECIDED
print(f"retire share p = {p:.2f}, 95 % Wilson {p_lo:.2f} to {p_hi:.2f}")


def end(p_retire, seam2, seam3, moves_stay_share):
    """Test-seconds at the end: every rule seam done, a share `p_retire` of the two-claim seconds retired."""
    moved = sum(min(r["seconds"] or 0.0, RULE_S) for r in moves)
    moved += moves_stay_share * sum((r["seconds"] or 0.0) - RULE_S for r in moves_big)
    kept = s(wiring) + (1 - p_retire) * s(two_claim) + RULE_S * len(two_claim)
    return nonscaffold + moved + kept - seam2 - seam3


cases = {
    f"central (p = {p:.2f}, seam 2 and 3 mid, no hidden carriers)": end(p, sum(SEAM2) / 2, sum(SEAM3) / 2, 0.0),
    "best (p at its upper bound, seams 2 and 3 high, no hidden carriers)": end(p_hi, SEAM2[1], SEAM3[1], 0.0),
    "worst (p at its lower bound, seams 2 and 3 low, half the big 'moves' seconds stay)":
        end(p_lo, SEAM2[0], SEAM3[0], 0.5),
    "SEL-188R's 'kept' row, re-based (p = 0, seams 2 and 3 mid)": end(0.0, sum(SEAM2) / 2, sum(SEAM3) / 2, 0.0),
    "SEL-188R's 'retired' row, re-based (p = 1, seams 2 and 3 mid)": end(1.0, sum(SEAM2) / 2, sum(SEAM3) / 2, 0.0),
}
for k, v in cases.items():
    print(f"{k}: {v:.0f} test-s = {v / parallel / 60:.1f} min")
now_lo = total_now - SEAM2[1] - SEAM3[1] - 25 - 16
now_hi = total_now - SEAM2[0] - SEAM3[0] - 25 - 16
print(f"suite now (after seams 2-5, estimated): {now_lo:.0f} to {now_hi:.0f} test-s = "
      f"{now_lo / parallel / 60:.1f} to {now_hi / parallel / 60:.1f} min")
