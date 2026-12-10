"""DIAG-008 ADDENDUM 01: how many files and directories does a seldon suite leave in its temporary root?

    python file_counts.py <scratch dir> [--every N] [--workers W] [--ceiling-s S]

The suite removes its own temporary root when it ends (`tests/pytest_basetemp.py`), so no record holds the count.
This runs a SAMPLE of the suite, every Nth test file of `tests/test_*.py` in name order, with `--basetemp` given
(the fixture then leaves the root in place), counts what is under the root when the run ends, and removes it. The
count is a LOWER BOUND on what the sample made: a file a test made and removed is not counted, nor is anything
written outside the root (`tempfile.mkdtemp` folders, git's own temporary files).

One run, under the ceiling given (default 540 s); at the ceiling the run's process group is killed and the count is
of what the tests finished by then had left, reported as such. No model call, no network; nothing outside the
scratch dir is written. It needs `.env` (Neo4j) as every seldon test run does.
"""
import argparse
import glob
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET


def count(root: str) -> dict:
    files = dirs = links = size = 0
    for base, dnames, fnames in os.walk(root):
        dirs += len(dnames)
        for name in fnames:
            path = os.path.join(base, name)
            if os.path.islink(path):
                links += 1
                continue
            files += 1
            try:
                size += os.lstat(path).st_size
            except OSError:
                pass  # removed between the walk and the stat by a process still exiting; the count stands
    return {"files": files, "dirs": dirs, "symlinks": links, "bytes": size}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("scratch")
    ap.add_argument("--every", type=int, default=20)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--ceiling-s", type=int, default=540)
    a = ap.parse_args()
    all_files = sorted(glob.glob("tests/test_*.py"))
    if not all_files:
        raise SystemExit("run from the repository root: no tests/test_*.py here")
    sample = all_files[:: a.every]
    os.makedirs(a.scratch, exist_ok=True)
    root = os.path.join(a.scratch, "basetemp")
    junit = os.path.join(a.scratch, "sample.junit.xml")
    for old in (root, junit):
        if os.path.isdir(old):
            shutil.rmtree(old)
        elif os.path.exists(old):
            os.remove(old)
    cmd = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest", *sample,
           "-q", "-p", "no:cacheprovider", "-n", str(a.workers), f"--basetemp={root}", f"--junitxml={junit}"]
    env = dict(os.environ, PYTHONPATH=os.getcwd() + os.pathsep + os.environ.get("PYTHONPATH", ""))
    start = time.monotonic()
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
    timed_out = False
    try:
        out, _ = proc.communicate(timeout=a.ceiling_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        os.killpg(proc.pid, signal.SIGKILL)
        out, _ = proc.communicate()
    seconds = round(time.monotonic() - start, 1)
    tests = None
    if os.path.exists(junit):
        suite = ET.parse(junit).getroot()
        suite = suite if suite.tag == "testsuite" else suite.find("testsuite")
        tests = {k: int(suite.get(k, 0)) for k in ("tests", "failures", "errors", "skipped")}
    left = count(root) if os.path.isdir(root) else None
    shutil.rmtree(root, ignore_errors=True)
    print(json.dumps({
        "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "head": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "test_files_in_suite": len(all_files), "sample_every": a.every, "sample_files": sample,
        "workers": a.workers, "seconds": seconds, "timed_out": timed_out, "exit": proc.returncode,
        "junit": tests, "left_in_basetemp": left, "pytest_last_line": (out.strip().splitlines() or [""])[-1],
    }, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
