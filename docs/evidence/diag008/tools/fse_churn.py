"""DIAG-008 ADDENDUM 01: does fseventsd's memory grow when files are made and removed, with and without a
subscriber that has stopped reading?

    python fse_churn.py <out.jsonl> <label> <rounds> [--subscriber stuck|drain --binary <path>]

One UNIT is one round: FILES_PER_ROUND files made in DIRS_PER_ROUND directories under a private folder in $TMPDIR
(where pytest's temporary roots are), then all of it removed. fseventsd's memory (`top`'s MEM, which counts
compressed and swapped pages) is read before the first round, after every round, and SETTLE_S seconds after the last.
With --subscriber, the compiled `stuck_subscriber` is started on the folder first and killed at the end, and the
memory is read again after it is gone.

Checkpoint plan (the `checkpointed-runs` skill): the unit is one round; the checkpoint is <out.jsonl>, one line per
reading, flushed and fsynced; a run is short (under two minutes) and holds no state worth resuming, so a killed run
is run again under a new label. Ceilings: MAX_ROUNDS rounds, and the run stops before a round if fseventsd's memory
has grown more than GROWTH_CEILING_MB over its first reading, so the experiment cannot itself fill the machine's
memory. No model call, no network.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

FILES_PER_ROUND = 50_000  # about a tenth of what one whole-suite gate leaves in its temporary root (file_counts.txt)
DIRS_PER_ROUND = 500
MAX_ROUNDS = 12
GROWTH_CEILING_MB = 300.0  # stop well short of anything the machine would feel
SETTLE_S = 15
AFTER_KILL_S = (5, 30)  # readings after the subscriber is killed


def fseventsd_pid() -> int:
    out = subprocess.run(["pgrep", "-x", "fseventsd"], capture_output=True, text=True, check=True).stdout.split()
    if len(out) != 1:
        raise SystemExit(f"expected one fseventsd, found {out}")
    return int(out[0])


def mem_mb(pid: int) -> float:
    """`top`'s MEM for the pid, in MB. top prints it with a K, M or G suffix (and a + or - for change)."""
    out = subprocess.run(["top", "-l", "1", "-pid", str(pid), "-stats", "pid,mem,cmprs,time"],
                         capture_output=True, text=True, check=True).stdout.strip().splitlines()
    row = out[-1].split()
    if row[0] != str(pid):
        raise SystemExit(f"top gave no row for pid {pid}: {out[-3:]}")
    text = row[1].rstrip("+-")
    scale = {"K": 1 / 1024, "M": 1.0, "G": 1024.0, "B": 1 / 1048576}[text[-1]]
    return round(float(text[:-1]) * scale, 3)


def churn(root: str) -> float:
    start = time.monotonic()
    per_dir = FILES_PER_ROUND // DIRS_PER_ROUND
    for d in range(DIRS_PER_ROUND):
        sub = os.path.join(root, f"d{d:04d}")
        os.mkdir(sub)
        for f in range(per_dir):
            with open(os.path.join(sub, f"f{f:03d}"), "w") as fh:
                fh.write("x")
    for d in range(DIRS_PER_ROUND):
        shutil.rmtree(os.path.join(root, f"d{d:04d}"))
    return round(time.monotonic() - start, 2)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("label")
    ap.add_argument("rounds", type=int)
    ap.add_argument("--subscriber", choices=("stuck", "drain"))
    ap.add_argument("--binary")
    a = ap.parse_args()
    if not 1 <= a.rounds <= MAX_ROUNDS:
        raise SystemExit(f"rounds must be 1 to {MAX_ROUNDS}")
    if a.subscriber and not (a.binary and os.access(a.binary, os.X_OK)):
        raise SystemExit("--subscriber needs --binary <the compiled stuck_subscriber>")

    pid = fseventsd_pid()
    root = tempfile.mkdtemp(prefix="diag008_churn_")
    out = open(a.out, "a", encoding="utf-8")

    def note(step: str, **more) -> float:
        m = mem_mb(pid)
        row = {"label": a.label, "step": step, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "fseventsd_pid": pid, "fseventsd_mem_mb": m, "load1": os.getloadavg()[0], **more}
        out.write(json.dumps(row) + "\n")
        out.flush()
        os.fsync(out.fileno())
        print(row, flush=True)
        return m

    sub = None
    sub_log = None
    try:
        first = note("before", folder=root, subscriber=a.subscriber)
        if a.subscriber:
            sub_log = open(os.path.join(root, "subscriber.out"), "w+")
            sub = subprocess.Popen([a.binary, root, a.subscriber], stdout=sub_log, stderr=subprocess.STDOUT)
            time.sleep(2)
            if sub.poll() is not None:
                raise SystemExit(f"the subscriber exited at once with {sub.returncode}")
            note("subscriber_started", subscriber_pid=sub.pid)
        for r in range(1, a.rounds + 1):
            seconds = churn(root)
            m = note("after_round", round=r, files=FILES_PER_ROUND, dirs=DIRS_PER_ROUND, churn_s=seconds)
            if m - first > GROWTH_CEILING_MB:
                note("ceiling", growth_mb=round(m - first, 1))
                break
        time.sleep(SETTLE_S)
        note("settled", after_s=SETTLE_S)
        if sub is not None:
            sub_log.flush()
            sub_log.seek(0)
            said = sub_log.read().strip().splitlines()
            sub.kill()
            sub.wait(timeout=10)
            note("subscriber_killed", subscriber_said=said[-4:])
            waited = 0
            for s in AFTER_KILL_S:
                time.sleep(s - waited)
                waited = s
                note("after_kill", after_s=s)
    finally:
        if sub is not None and sub.poll() is None:
            sub.kill()
        if sub_log is not None:
            sub_log.close()
        shutil.rmtree(root, ignore_errors=True)
        out.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
