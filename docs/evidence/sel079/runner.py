"""SEL-079: run one pytest node (or file) N times, `conc` at a time, beside `burners` CPU burners (SEL-078's shape).

usage: python runner.py <tree> <out_dir> <runs> <conc> <burners> <node> [untracked]
Each run gets its own --basetemp and -p no:randomly. Writes <out_dir>/summary.txt, one line per run, then `EXIT=0`.
SEL079_TIMING is <out_dir>/timing_<i>.txt per run (the instrumented `_wait_settled` appends settle times there).
"""
import os
import subprocess
import sys
import time
from pathlib import Path

tree, out = Path(sys.argv[1]), Path(sys.argv[2])
runs, conc, burners, node = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
untracked = len(sys.argv) > 7 and sys.argv[7] == "untracked"
out.mkdir(parents=True, exist_ok=True)
summary = out / "summary.txt"
burn = [subprocess.Popen(["/usr/bin/yes"], stdout=subprocess.DEVNULL) for _ in range(burners)]
fails = 0
try:
    with open(summary, "a") as fh:
        fh.write(f"tree={tree} rev={(tree / 'REV').read_text().strip() if (tree / 'REV').exists() else '?'} "
                 f"node={node} runs={runs} conc={conc} burners={burners} untracked={untracked} "
                 f"started={time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
    i = 0
    while i < runs:
        batch = []
        for _ in range(min(conc, runs - i)):
            log = out / f"run_{i}.log"
            env = {**os.environ, "PYTHONPATH": str(tree), "SEL079_TIMING": str(out / f"timing_{i}.txt")}
            if untracked:
                env["SEL079_UNTRACKED"] = "1"
            cmd = [sys.executable, "-m", "dotenv", "-f", str(tree / ".env"), "run", "--", sys.executable, "-m",
                   "pytest", *node.split(), "-q", "-p", "no:cacheprovider", "-p", "no:randomly",
                   f"--basetemp={out / f'bt_{i}'}"]
            batch.append((i, time.time(), subprocess.Popen(cmd, cwd=tree, env=env, stdout=open(log, "w"),
                                                          stderr=subprocess.STDOUT)))
            i += 1
        for idx, t0, p in batch:
            rc = p.wait()
            fails += rc != 0
            load = os.getloadavg()[0]
            with open(summary, "a") as fh:
                fh.write(f"run {idx} rc={rc} secs={time.time() - t0:.1f} load1={load:.1f}\n")
finally:
    for b in burn:
        b.kill()
with open(summary, "a") as fh:
    fh.write(f"runs={runs} failures={fails}\nEXIT=0\n")
