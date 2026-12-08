"""SEL-187 step 4: start the before and after runs side by side, detached, so both see the same load.

Before is this branch's base (SEL-184 and SEL-190 merged), after is the template commit. Each writes
`<out>/<label>.out`, which ends in `<label> DONE`; poll that.

Usage: python launch_before_after.py <worktree> <out dir> <before rev> <after rev>
"""
import subprocess
import sys

tree, out, before, after = sys.argv[1:5]
FILES = ["tests/test_dispatch_launch.py", "tests/test_dispatch_parallel.py",
         "tests/test_sel054_identity_and_controls.py", "tests/test_sel098_kept_hold.py",
         "tests/test_sel024_gate_record.py",
         "tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py",
         "tests/test_dispatch_serial_transcript.py"]
for label, rev in (("before", before), ("after", after)):
    subprocess.Popen([sys.executable, f"{tree}/docs/evidence/sel187/tools/before_after.py", tree, rev, out, label,
                      *FILES], cwd=tree, stdout=open(f"{out}/{label}.out", "w"), stderr=subprocess.STDOUT,
                     start_new_session=True)
print("launched", flush=True)
