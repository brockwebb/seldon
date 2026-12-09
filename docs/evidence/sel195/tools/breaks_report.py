"""SEL-195: which tests each hand-made break and seed failed, from the runs' JUnit files.

Usage: python breaks_report.py <out_dir> <label> [<label> ...]
Prints, per label, the run's totals and each failing test. Each test is marked `in-process` (the rule files
`test_merge_decision.py` and `test_worktree_shared_state.py`'s two check tests) or `file` (any other test, named by
its file). A failure is a `<failure>` or `<error>` element.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

IN_PROCESS = {("tests.test_merge_decision", None),
              ("tests.test_worktree_shared_state", "test_check_union_text_names_malformed_lines_and_duplicate_ids"),
              ("tests.test_worktree_shared_state", "test_check_union_text_against_a_base_reports_only_what_the_branch_added")}


def kind(tc) -> str:
    cls, name = tc.get("classname", ""), tc.get("name", "")
    return "in-process" if (cls, None) in IN_PROCESS or (cls, name) in IN_PROCESS else "file"


out = Path(sys.argv[1])
for label in sys.argv[2:]:
    path = out / f"{label}.xml"
    if not path.exists():
        print(f"## {label}: no JUnit ({path})\n")
        continue
    cases = list(ET.parse(path).getroot().iter("testcase"))
    failed = [tc for tc in cases if tc.find("failure") is not None or tc.find("error") is not None]
    print(f"## {label}: {len(cases)} tests, {len(failed)} failed")
    for tc in failed:
        print(f"- {kind(tc)}: {tc.get('classname')}::{tc.get('name')}")
    print()
