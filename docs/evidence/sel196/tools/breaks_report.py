"""SEL-196: which tests each hand-made break and seed failed, from the runs' JUnit files (SEL-195's report, re-pointed).

Usage: python breaks_report.py <out_dir> <label> [<label> ...]
Prints, per label, the run's totals, its EXIT line, and each failing test. A test is marked `in-process` (the rule file
`test_gate_record_rule.py`, or one of test_sel024's tests that runs no pass: the declaration and the scratch-repository
tests) or `pass` (a test that drives a merge round). A failure is a `<failure>` or `<error>` element.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PASS_PREFIXES = ("test_fixture_", "test_no_declaration_merges_as_today", "test_record_pass_",
                 "test_dispatch_serial_transcript")


def kind(tc) -> str:
    cls, name = tc.get("classname", ""), tc.get("name", "")
    if cls == "tests.test_gate_record_rule":
        return "in-process"
    if cls == "tests.test_dispatch_serial_transcript" or name.startswith(PASS_PREFIXES):
        return "pass"
    return "in-process"


out = Path(sys.argv[1])
for label in sys.argv[2:]:
    path = out / f"{label}.xml"
    log = out / f"{label}.log"
    exit_line = next((ln for ln in log.read_text().splitlines() if ln.startswith("EXIT=")), "no EXIT") \
        if log.exists() else "no log"
    if not path.exists():
        print(f"## {label}: no JUnit ({exit_line})\n")
        continue
    cases = list(ET.parse(path).getroot().iter("testcase"))
    failed = [tc for tc in cases if tc.find("failure") is not None or tc.find("error") is not None]
    print(f"## {label}: {len(cases)} tests, {len(failed)} failed ({exit_line})")
    for tc in failed:
        print(f"- {kind(tc)}: {tc.get('classname')}::{tc.get('name')}")
    print()
