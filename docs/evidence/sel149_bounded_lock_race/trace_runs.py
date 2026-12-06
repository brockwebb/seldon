"""Run the bounded test alone on a tree N times with the trace plugin; print the trace of each failure and one pass."""
import os
import subprocess
import sys

TREE, N = sys.argv[1], int(sys.argv[2])
NODE = ("tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py::"
        "test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged")
env = dict(os.environ, PYTHONPATH=f"{TREE}:/tmp/sel154")
shown_pass = False
fails = 0
for i in range(N):
    p = subprocess.run([sys.executable, "-m", "pytest", NODE, "-p", "no:randomly", "-p", "trace_plugin", "-q", "-s",
                        "-p", "no:cacheprovider"], cwd=TREE, env=env, capture_output=True, text=True)
    out = p.stdout
    if p.returncode:
        fails += 1
        tr = out[out.find("TRACE"):].split("====")[0]
        err = [ln for ln in out.splitlines() if ln.startswith("E ")][:3]
        print(f"--- run {i} FAILED\n{tr}\n" + "\n".join(err))
    elif not shown_pass:
        shown_pass = True
        print(f"--- run {i} passed\n" + out[out.find("TRACE"):].split("====")[0])
print(f"fails={fails}/{N}")
