"""SEL-159: run the two-worktree ledger-lock test's procedure many times under load and record every run.

    python docs/evidence/sel159/reproduce.py MODE RUNS WORKERS OUT.jsonl [--load SPINNERS]

MODE ``old`` runs the procedure the test had before SEL-159 (start both reservers, a fixed ``time.sleep(0.5)``, write
``go``), copied below as ``OLD_RESERVER`` with one addition: each reserver prints, besides its grant count, the wall
time at which it finished its imports and ``primary_checkout`` (the moment the fixed test now waits for). That time
does not change what the reserver does; it lets a red say whether its late reserver was ready before ``go``.

MODE ``new`` runs the test's own code (``tests.test_worktree_shared_state._reserve_in_both_worktrees``), so what is
measured is the fixed test itself, not a copy.

WORKERS processes run the RUNS between them (each its share), beside SPINNERS busy-loop processes and two processes
forking ``/usr/bin/true`` (the method of factory FAC-255, ``../factory/docs/evidence/fac255/busy_load.py``): a slow
Python start under CPU and fork pressure is the window under suspicion. Each run is one JSON line in OUT.jsonl with
its ``granted``, ``load1``, and in ``old`` mode each reserver's ready time relative to the moment ``go`` was written.
Prints ``EXIT <reds>`` last.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from tests import test_worktree_shared_state as T  # noqa: E402

#: The reserver as it was before SEL-159 (tests/test_worktree_shared_state.py at 3aa59eb2), plus the ready-time print.
OLD_RESERVER = r'''
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, {repo!r})
from seldon.core.worktree import locked, primary_checkout
ledger = primary_checkout(Path.cwd()) / "state" / "spend_ledger.jsonl"
ready_at = time.time()
while not Path({go!r}).exists():
    time.sleep(0.01)
granted = 0
for i in range({tries}):
    with locked(ledger) as fh:
        fh.seek(0)
        used = sum(json.loads(l)["tokens"] for l in fh if l.strip())
        if used + {step} <= {cap}:
            time.sleep(0.002)   # widen the read-to-append window a race would need
            fh.write(json.dumps({{"who": sys.argv[1], "i": i, "tokens": {step}}}) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
            granted += 1
print(granted, ready_at)
'''


#: MODE ``diag``: the fixed test's procedure (ready files, then go) with a reserver that also reports, as wall times,
#: when it saw ``go``, when it first asked for the lock, and its first and last grant. Added after the ``new`` round's
#: one red (both ready before go, ``granted == [30, 0]``) to tell an unfair lock (the starved one asked while the other
#: was still granting) from a late start after go (the starved one first asked after the other's last grant).
DIAG_RESERVER = r'''
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, {repo!r})
from seldon.core.worktree import locked, primary_checkout
ledger = primary_checkout(Path.cwd()) / "state" / "spend_ledger.jsonl"
Path({ready!r} + sys.argv[1]).write_text("ready")
while not Path({go!r}).exists():
    time.sleep(0.01)
t = {{"saw_go": time.time(), "first_ask": None, "first_grant": None, "last_grant": None, "last_ask": None}}
granted = 0
for i in range({tries}):
    t["last_ask"] = time.time()
    if t["first_ask"] is None:
        t["first_ask"] = t["last_ask"]
    with locked(ledger) as fh:
        fh.seek(0)
        used = sum(json.loads(l)["tokens"] for l in fh if l.strip())
        if used + {step} <= {cap}:
            time.sleep(0.002)
            fh.write(json.dumps({{"who": sys.argv[1], "i": i, "tokens": {step}}}) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
            granted += 1
            t["last_grant"] = time.time()
            if t["first_grant"] is None:
                t["first_grant"] = t["last_grant"]
print(json.dumps({{"granted": granted, **t}}))
'''


def _diag_run(tmp: Path) -> dict:
    """The fixed test's order (both ready, then go), with the timed reserver."""
    p = T._ledger_repo(tmp)
    go, ready, script = tmp / "go", tmp / "ready-", tmp / "reserve.py"
    script.write_text(DIAG_RESERVER.format(repo=str(REPO), go=str(go), ready=str(ready), tries=T.TRIES,
                                           step=T.STEP, cap=T.CAP))
    names = ("wa", "wb")
    procs = [subprocess.Popen([sys.executable, str(script), name], cwd=p / ".worktrees" / name,
                              stdout=subprocess.PIPE, text=True) for name in names]
    deadline = time.monotonic() + T.READY_TIMEOUT_S
    while not all(Path(f"{ready}{n}").exists() for n in names):
        if time.monotonic() > deadline:
            raise TimeoutError("reservers not ready")
        time.sleep(0.01)
    go.write_text("go")
    go_at = time.time()
    outs = [json.loads(proc.communicate(timeout=120)[0]) for proc in procs]
    rel = {k: [None if o[k] is None else round(o[k] - go_at, 4) for o in outs]
           for k in ("saw_go", "first_ask", "first_grant", "last_grant", "last_ask")}
    return {"granted": [o["granted"] for o in outs], **rel}


def _old_run(tmp: Path) -> dict:
    """The pre-SEL-159 test body, step for step."""
    p = T._ledger_repo(tmp)
    go = tmp / "go"
    script = tmp / "reserve.py"
    script.write_text(OLD_RESERVER.format(repo=str(REPO), go=str(go), tries=T.TRIES, step=T.STEP, cap=T.CAP))
    procs = [subprocess.Popen([sys.executable, str(script), name], cwd=p / ".worktrees" / name,
                              stdout=subprocess.PIPE, text=True) for name in ("wa", "wb")]
    time.sleep(0.5)
    go.write_text("go")
    go_at = time.time()
    outs = [proc.communicate(timeout=120)[0].split() for proc in procs]
    return {"granted": [int(o[0]) for o in outs],
            "ready_after_go_s": [round(float(o[1]) - go_at, 3) for o in outs]}


def _new_run(tmp: Path) -> dict:
    """The fixed test's own procedure."""
    p = T._ledger_repo(tmp)
    return {"granted": T._reserve_in_both_worktrees(p, tmp)}


def _worker(mode: str, runs: int, wid: int, out: str) -> None:
    run = {"old": _old_run, "new": _new_run, "diag": _diag_run}[mode]
    for n in range(runs):
        with tempfile.TemporaryDirectory(prefix="sel159_") as d:
            rec = {"mode": mode, "worker": wid, "n": n, "load1": round(os.getloadavg()[0], 1)}
            try:
                rec.update(run(Path(d)))
                rec["red"] = not all(g > 0 for g in rec["granted"]) or sum(rec["granted"]) != T.CAP // T.STEP
            except Exception as exc:  # recorded, not swallowed: an error is a red of its own kind
                rec.update(red=True, error=f"{type(exc).__name__}: {exc}")
        with open(out, "a") as fh:
            fh.write(json.dumps(rec) + "\n")


def _spin(until: float) -> None:
    x = 0
    while time.time() < until:
        x += 1


def _forks(until: float) -> None:
    while time.time() < until:
        subprocess.run(["/usr/bin/true"])


def main() -> int:
    mode, runs, workers, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    spinners = int(sys.argv[sys.argv.index("--load") + 1]) if "--load" in sys.argv else 0
    if mode not in ("old", "new", "diag"):
        raise SystemExit(f"MODE must be old, new or diag, not {mode!r}")
    until = time.time() + 3600   # the load outlives any bounded run; it is terminated below
    load = [mp.Process(target=_spin, args=(until,)) for _ in range(spinners)]
    load += [mp.Process(target=_forks, args=(until,)) for _ in range(2 if spinners else 0)]
    for proc in load:
        proc.start()
    shares = [runs // workers + (1 if i < runs % workers else 0) for i in range(workers)]
    ws = [mp.Process(target=_worker, args=(mode, k, i, out)) for i, k in enumerate(shares)]
    try:
        for w in ws:
            w.start()
        for w in ws:
            w.join()
    finally:
        for proc in load:
            proc.terminate()
    recs = [json.loads(ln) for ln in Path(out).read_text().splitlines() if ln.strip()]
    reds = [r for r in recs if r["red"]]
    for r in reds:
        print("RED", json.dumps(r))
    print(f"runs {len(recs)} reds {len(reds)}")
    print(f"EXIT {len(reds)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
