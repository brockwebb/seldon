"""SEL-207: run the changed two-worktree ledger-lock test many times under SEL-159's load and record every run.

    python docs/evidence/sel207/reproduce.py RUNS WORKERS OUT.jsonl [--load SPINNERS]

Each run is the test's own procedure and its own checks: ``tests.test_worktree_shared_state._ledger_repo``,
``_reserve_in_both_worktrees`` and ``_assert_one_cap_under_contention``, so what is measured is the test, not a copy.
A red is a run whose checks raised (any exception, recorded with its message). Each run also records each
reserver's grant count and asking window relative to the earlier first ask, so a lopsided split (``min(granted) <= 1``,
the barging SEL-159 measured) can be counted among the passes.

The load is SEL-159's, reused from its harness (``docs/evidence/sel159/reproduce.py``: ``_spin`` busy loops and two
``_forks`` processes forking ``/usr/bin/true``). Prints ``EXIT <reds>`` last.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "docs" / "evidence" / "sel159"))

from tests import test_worktree_shared_state as T  # noqa: E402
from reproduce import _forks, _spin  # noqa: E402  (SEL-159's load, as is)


def _run(tmp: Path) -> dict:
    p = T._ledger_repo(tmp)
    recs = T._reserve_in_both_worktrees(p, tmp)
    t0 = min(r["first_ask"] for r in recs)
    out = {"granted": [r["granted"] for r in recs],
           "first_ask": [round(r["first_ask"] - t0, 4) for r in recs],
           "last_ask": [round(r["last_ask"] - t0, 4) for r in recs]}
    try:
        T._assert_one_cap_under_contention(p, recs)
    except AssertionError as exc:
        out.update(red=True, error=f"AssertionError: {exc}")
    return out


def _worker(runs: int, wid: int, out: str) -> None:
    for n in range(runs):
        with tempfile.TemporaryDirectory(prefix="sel207_") as d:
            rec = {"worker": wid, "n": n, "load1": round(os.getloadavg()[0], 1), "red": False}
            try:
                rec.update(_run(Path(d)))
            except Exception as exc:  # recorded, not swallowed: an error is a red of its own kind
                rec.update(red=True, error=f"{type(exc).__name__}: {exc}")
        with open(out, "a") as fh:
            fh.write(json.dumps(rec) + "\n")


def main() -> int:
    runs, workers, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    spinners = int(sys.argv[sys.argv.index("--load") + 1]) if "--load" in sys.argv else 0
    until = time.time() + 3600   # the load outlives any bounded run; it is terminated below
    load = [mp.Process(target=_spin, args=(until,)) for _ in range(spinners)]
    load += [mp.Process(target=_forks, args=(until,)) for _ in range(2 if spinners else 0)]
    for proc in load:
        proc.start()
    shares = [runs // workers + (1 if i < runs % workers else 0) for i in range(workers)]
    ws = [mp.Process(target=_worker, args=(k, i, out)) for i, k in enumerate(shares)]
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
    lopsided = [r for r in recs if not r["red"] and min(r["granted"]) <= 1]
    print(f"runs {len(recs)} reds {len(reds)} passes with min(granted) <= 1: {len(lopsided)}")
    print(f"EXIT {len(reds)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
