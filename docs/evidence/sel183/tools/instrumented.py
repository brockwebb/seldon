"""SEL-183 Part B: (1) one instrumented serial run of tests/test_dispatch_launch.py (process log + per-test windows +
in-process Neo4j); (2) cProfile of four tests, each alone in-process.
Usage: python instrumented.py <worktree>
"""
import os
import subprocess
import sys
import time

tree = sys.argv[1]
P = "/tmp/sel183/prof"
F = "tests/test_dispatch_launch.py::"
for f in ("/tmp/sel183/proc.jsonl", "/tmp/sel183/tests.jsonl"):
    if os.path.exists(f):
        os.remove(f)
env = dict(os.environ)
env["PYTHONPATH"] = f"{P}:{tree}"
env["PATH"] = f"{P}/shim:" + env["PATH"]
env["SEL183_PROC_LOG"] = "/tmp/sel183/proc.jsonl"
env["SEL183_TEST_LOG"] = "/tmp/sel183/tests.jsonl"
base = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--"]
t0 = time.time()
rc = subprocess.call(base + [sys.executable, "-m", "pytest", "tests/test_dispatch_launch.py", "-p", "no:randomly",
                             "-p", "no:cacheprovider", "-p", "sel183_prof", "-q"],
                     cwd=tree, env=env, stdout=open("/tmp/sel183/instr.log", "w"), stderr=subprocess.STDOUT)
print(f"instrumented rc={rc} wall={time.time()-t0:.1f}s", flush=True)

env2 = dict(os.environ)
env2["PYTHONPATH"] = tree
for name in ("test_the_dispatcher_commits_the_registration_record_with_the_file_it_records",
             "test_a_clean_task_is_claimed_launched_and_finished",
             "test_a_pass_with_nothing_eligible_writes_no_event",
             "test_status_writes_no_event_and_reports_the_vector",
             "test_an_allowlist_task_is_launched_with_its_hosts"):
    t0 = time.time()
    rc = subprocess.call(base + [sys.executable, "-m", "cProfile", "-o", f"/tmp/sel183/cprof_{name}.prof",
                                 "-m", "pytest", F + name, "-p", "no:randomly", "-p", "no:cacheprovider", "-q"],
                         cwd=tree, env=env2, stdout=open(f"/tmp/sel183/cprof_{name}.log", "w"),
                         stderr=subprocess.STDOUT)
    print(f"cprofile {name} rc={rc} wall={time.time()-t0:.1f}s", flush=True)
