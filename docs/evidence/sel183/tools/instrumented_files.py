"""SEL-183 Part B (extension): the instrumented serial run of instrumented.py over other test files, one pytest each,
each with its own process and test logs, so the controls probe and register read can be counted beyond one file.
Usage: python instrumented_files.py <worktree> <outdir> <test_file>...
"""
import os
import subprocess
import sys
import time

tree, outdir, files = sys.argv[1], sys.argv[2], sys.argv[3:]
P = "/tmp/sel183/prof"
os.makedirs(outdir, exist_ok=True)
for tf in files:
    stem = os.path.basename(tf)[:-3]
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{P}:{tree}"
    env["PATH"] = f"{P}/shim:" + env["PATH"]
    env["SEL183_PROC_LOG"] = f"{outdir}/{stem}.proc.jsonl"
    env["SEL183_TEST_LOG"] = f"{outdir}/{stem}.tests.jsonl"
    for k in ("SEL183_PROC_LOG", "SEL183_TEST_LOG"):
        if os.path.exists(env[k]):
            os.remove(env[k])
    t0 = time.time()
    rc = subprocess.call([sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest", tf,
                          "-p", "no:randomly", "-p", "no:cacheprovider", "-p", "sel183_prof", "-q"],
                         cwd=tree, env=env, stdout=open(f"{outdir}/{stem}.log", "w"), stderr=subprocess.STDOUT)
    print(f"{stem} rc={rc} wall={time.time()-t0:.1f}s", flush=True)
