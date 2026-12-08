"""SEL-193: test-seconds of the three files, and of plan item 4's tests, per JUnit.

Usage: python seconds.py <label>=<junit.xml> [...]
"""
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

ITEM4 = ("test_overlapping_tasks_serialize", "test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones",
         "test_the_holders_redrive_goes_first_among_launches")
NEW = ("test_the_later_of_two_overlapping_tasks_waits_while_the_first_runs_and_launches_after_it",
       "test_an_exclusive_task_runs_between_the_running_task_and_a_later_disjoint_one",
       "test_a_kept_redrive_goes_ahead_of_older_work_into_the_plan_under_both_modes")

for arg in sys.argv[1:]:
    label, path = arg.split("=", 1)
    files, item4, new, n = defaultdict(float), {}, {}, 0
    for tc in ET.parse(path).getroot().iter("testcase"):
        n += 1
        t = float(tc.get("time") or 0)
        files[tc.get("classname")] += t
        name = tc.get("name")
        if name.split("[")[0] in ITEM4 and "concurrency" not in tc.get("classname"):
            item4[name] = t
        if name.split("[")[0] in NEW:
            new[name] = t
    print(f"## {label}: {n} tests, {sum(files.values()):.1f} test-s")
    for f, s in sorted(files.items()):
        print(f"- {f}: {s:.1f}")
    for name, s in sorted(item4.items()):
        print(f"- item 4 whole-pass: {name}: {s:.2f}")
    for name, s in sorted(new.items()):
        print(f"- new in-process: {name}: {s:.3f}")
    print()
