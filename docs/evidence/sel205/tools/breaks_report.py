"""SEL-205: which tests each hand-made break and seed failed, from the runs' JUnit files (SEL-196's report, re-pointed).

Usage: python breaks_report.py <out_dir> <label> [<label> ...]
Prints, per label, the run's totals, its EXIT line, and each failing test, marked `rule` (tests/test_finish_rule.py,
in process), `plan` (one of the plan's three tests in tests/test_dispatch_launch.py) or `pass` (any other test, which
drives a dispatcher pass). A failure is a `<failure>` or `<error>` element. The JUnit's own `classname` is printed
because the log's last line is pytest's summary, not a list.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PLAN = ("test_a_failing_session_blocks_the_task_and_is_never_retried",
        "test_a_zero_exit_with_no_result_file_still_blocks",
        "test_a_result_not_committed_on_the_branch_still_blocks")


def kind(tc) -> str:
    cls, name = tc.get("classname", ""), tc.get("name", "")
    if cls == "tests.test_finish_rule":
        return "rule"
    if cls == "tests.test_dispatch_launch" and name in PLAN:
        return "plan"
    return "pass"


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
