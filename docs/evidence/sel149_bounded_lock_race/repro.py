"""SEL-154 step 2/3: run SEL-149's bounded-lock test repeatedly on a tree, alone or under load.

Checkpointed per run (CLAUDE.md s15): each run appends one JSON line to <out>; a re-run skips the keys already there.
Usage: python repro.py <tree> <label> <alone|load> <n> <out.jsonl>
  alone: the one test, `-p no:randomly -x`, serial, nothing beside it.
  load:  CONCURRENT serial copies of the one test at once, BURNERS CPU-bound processes beside them (n = rounds; each
         round is CONCURRENT samples).
  file:  the whole file at `-n 4` (the gate's shape, Neo4j tests included) with BURNERS CPU-bound processes beside it.
"""
import json
import os
import subprocess
import sys
import time

TREE, LABEL, MODE, N, OUT = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
ENV_FILE = "/Users/brock/GitHub/seldon/.env"
FILE = "tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py"
TEST = "test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged"
BURNERS = 8
CONCURRENT = 4
PROGRESS_EVERY = 10

done = set()
if os.path.exists(OUT):
    with open(OUT) as f:
        for line in f:
            r = json.loads(line)
            done.add((r["label"], r["mode"], r["i"]))

env = dict(os.environ, PYTHONPATH=TREE)
burners = []
if MODE in ("load", "file"):
    for _ in range(BURNERS):
        burners.append(subprocess.Popen([sys.executable, "-c", "while True: pass"]))
try:
    t0 = time.time()
    for i in range(N):
        if (LABEL, MODE, i) in done:
            continue
        if MODE == "file":
            targets = [[FILE, "-n", "4"]]
        else:
            # alone: one serial copy; load: CONCURRENT serial copies at once, beside the burners.
            targets = [[f"{FILE}::{TEST}", "-p", "no:randomly", "-x"]] * (CONCURRENT if MODE == "load" else 1)
        procs = []
        for target in targets:
            cmd = [sys.executable, "-m", "dotenv", "-f", ENV_FILE, "run", "--", sys.executable, "-m", "pytest",
                   *target, "-q", "-p", "no:cacheprovider", "-rfE"]
            procs.append(subprocess.Popen(cmd, cwd=TREE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                          text=True))
        for j, p in enumerate(procs):
            text = p.communicate()[0]
            bounded_failed = f"FAILED {FILE}::{TEST}" in text
            other_failed = [ln for ln in text.splitlines() if ln.startswith(("FAILED", "ERROR")) and TEST not in ln]
            summary = [ln for ln in text.splitlines() if " passed" in ln or " failed" in ln][-1:]
            row = {"label": LABEL, "mode": MODE, "i": i, "copy": j, "rc": p.returncode,
                   "bounded_failed": bounded_failed, "other_failed": other_failed,
                   "summary": summary[0] if summary else text[-400:]}
            with open(OUT, "a") as f:
                f.write(json.dumps(row) + "\n")
                f.flush()
                os.fsync(f.fileno())
        if (i + 1) % PROGRESS_EVERY == 0:
            print(f"{LABEL} {MODE} {i + 1}/{N} {time.time() - t0:.0f}s", flush=True)
finally:
    for b in burners:
        b.kill()
rows = [json.loads(ln) for ln in open(OUT)]
mine = [r for r in rows if r["label"] == LABEL and r["mode"] == MODE]
print(f"{LABEL} {MODE}: n={len(mine)} bounded_failed={sum(r['bounded_failed'] for r in mine)} "
      f"other_failed_runs={sum(bool(r['other_failed']) for r in mine)} rc_nonzero={sum(r['rc'] != 0 for r in mine)}")
