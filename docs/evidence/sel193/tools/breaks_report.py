"""SEL-193: which tests each hand-made break and seed failed, from the runs' JUnit files.

Usage: python breaks_report.py <out_dir> <label> [<label> ...]
Prints, per label, the failing tests, each marked `pass` (a whole-pass test: it runs `seldon dispatch once` on the
scaffold) or `in-process`, and the run's totals. A failure is a `<failure>` or `<error>` element.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# The whole-pass tests among the runs' files: every test of test_dispatch_parallel.py, and the ones of the two
# sel098 files that take the scaffold's `dc` fixture with neo4j (named here, as the files name them).
WHOLE_PASS_FILES = {"tests.test_dispatch_parallel"}
WHOLE_PASS_TESTS = {
    "test_the_holders_redrive_goes_first_among_launches",
    "test_a_merge_meeting_a_held_path_waits_then_proceeds_and_records_the_lapse",
    "test_a_waiting_merge_proceeds_as_soon_as_the_holder_ends",
    "test_two_undeclared_tasks_launch_together_under_optimistic_and_both_merge",
    "test_the_same_two_tasks_under_declared_run_one_at_a_time",
    "test_under_optimistic_a_writes_edge_still_holds_two_undeclared_tasks_apart",
}


#: The files the classification above covers; a failure elsewhere is reported as `other file` (read it by hand).
CLASSED_FILES = WHOLE_PASS_FILES | {"tests.test_dispatch_concurrency", "tests.test_sel098_kept_hold",
                                    "tests.test_sel098_optimistic_launch", "tests.test_finished_work_lands_first"}


def kind(tc) -> str:
    cls, name = tc.get("classname", ""), tc.get("name", "").split("[")[0]
    if cls not in CLASSED_FILES:
        return "other file"
    return "pass" if cls in WHOLE_PASS_FILES or name in WHOLE_PASS_TESTS else "in-process"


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
