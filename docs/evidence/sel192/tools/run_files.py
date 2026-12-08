"""SEL-192: run test files one pytest each, serially, in a given tree, either plain (JUnit only) or instrumented
(the git shim on PATH, the caller hook and the test-window plugin on PYTHONPATH). Writes `<outdir>/EXIT` with the
return codes when done, so a detached run can be polled to its end.

Usage: python run_files.py <tree> <outdir> plain|instr <test_file>... [--detach]
The .env is the tree's own (a link to the primary's in a worktree; a git-archive copy gets one made by the caller).
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if a != "--detach"]
if "--detach" in sys.argv[1:]:
    subprocess.Popen([sys.executable, os.path.abspath(__file__), *args], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    print("detached")
    sys.exit(0)

tree, outdir, mode, files = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2], args[3:]
if mode not in ("plain", "instr"):
    sys.exit(f"mode must be plain or instr, got {mode!r}")
os.makedirs(outdir, exist_ok=True)
if os.path.exists(f"{outdir}/EXIT"):
    os.remove(f"{outdir}/EXIT")
prof = os.path.join(HERE, "prof")
codes = []
with open(f"{outdir}/progress.log", "a") as progress:
    for tf in files:
        stem = os.path.basename(tf)[:-3]
        env = dict(os.environ)
        cmd = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest", tf,
               "-p", "no:randomly", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
               f"--junitxml={outdir}/{stem}.junit.xml"]
        if mode == "instr":
            env["PYTHONPATH"] = f"{prof}:{tree}"
            env["PATH"] = f"{prof}/shim:" + env["PATH"]
            for k, suffix in (("SEL192_GIT_LOG", "git"), ("SEL192_CALLER_LOG", "caller"),
                              ("SEL192_TEST_LOG", "tests")):
                env[k] = f"{outdir}/{stem}.{suffix}.jsonl"
                if os.path.exists(env[k]):
                    os.remove(env[k])
            cmd += ["-p", "sel192_prof"]
        else:
            env["PYTHONPATH"] = tree
        t0 = time.time()
        rc = subprocess.call(cmd, cwd=tree, env=env, stdout=open(f"{outdir}/{stem}.log", "w"),
                             stderr=subprocess.STDOUT)
        codes.append(rc)
        progress.write(f"{time.strftime('%H:%M:%S')} {stem} rc={rc} wall={time.time() - t0:.1f}s "
                       f"load={os.getloadavg()[0]:.1f}\n")
        progress.flush()
with open(f"{outdir}/EXIT", "w") as f:
    f.write(f"EXIT={max(codes) if codes else 0} codes={codes}\n")
