"""DIAG-006: supersede the copy of SEL-214 this session filed without a task number.

The first `seldon cc file` of the draft had no `SEL-NNN:` at the head of its title, so its file took no token
(`cc_tasks/2026-12-10_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an.md`, task f0065072).
factory's register reads a fix line in a file with no code as `uncoded`, so that copy's line would never be
counted as a fix of its class. The same text was filed again as SEL-214 (task fa7e3217); this closes the first.
Run once, from anywhere; prints the command's output and exit code.
    python supersede_unnumbered.py <unnumbered task id> <SEL-214's task id>
"""
import subprocess
import sys

PRIMARY = "/Users/brock/GitHub/seldon"
old, new = sys.argv[1], sys.argv[2]
reason = ("filed by seldon DIAG-006 without a task number in its title, so its file name carries no token and "
          "factory's failure-class register would read its fix line as uncoded; the same text is filed as SEL-214 "
          f"({new[:8]})")
r = subprocess.run(["seldon", "task", "supersede", old, "--reason", reason, "--superseded-by", new],
                   cwd=PRIMARY, capture_output=True, text=True, timeout=300)
print(r.stdout[-2000:])
print("[stderr]", r.stderr[-1500:])
print("EXIT", r.returncode)
