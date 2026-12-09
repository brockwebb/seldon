"""SEL-205 (prediction H5): does each seed fail the same tests on the base and on the branch?

Usage: python seed_compare.py <out_dir> <seed> [<seed> ...]
Compares `<seed>_base.xml` with `<seed>_branch.xml` over the tests both trees hold (the branch adds the rule file
and lacks the two retired tests), and prints the counts and any test whose verdict differs. The retired tests' base
verdicts are printed apart, as is the rule file's count of failures on the branch.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def verdicts(path: Path) -> dict:
    out = {}
    for tc in ET.parse(path).getroot().iter("testcase"):
        bad = tc.find("failure") is not None or tc.find("error") is not None
        out[f"{tc.get('classname')}::{tc.get('name')}"] = "fail" if bad else "pass"
    return out


d = Path(sys.argv[1])
for seed in sys.argv[2:]:
    b, r = verdicts(d / f"{seed}_base.xml"), verdicts(d / f"{seed}_branch.xml")
    common = sorted(set(b) & set(r))
    differ = [t for t in common if b[t] != r[t]]
    retired = {t: v for t, v in b.items() if t not in r}
    rule_fail = sum(1 for t, v in r.items() if t.startswith("tests.test_finish_rule::") and v == "fail")
    print(f"{seed}: common {len(common)}, failing base {sum(b[t] == 'fail' for t in common)}, "
          f"branch {sum(r[t] == 'fail' for t in common)}, verdicts differ {len(differ)}; "
          f"retired on base {retired}; rule-file failures on branch {rule_fail}")
    for t in differ:
        print(f"  DIFFERS: {t} base={b[t]} branch={r[t]}")
