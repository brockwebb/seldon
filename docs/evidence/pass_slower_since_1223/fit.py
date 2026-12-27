"""SEL-350: how much of the rise in lease-to-claim time goes with the waiting tasks, the load and the release.

    python docs/evidence/pass_slower_since_1223/fit.py <repository path> [--since 2026-12-19] [--load 30] [--cap 600]

Read-only; numpy for the least squares. One row per launching pass (`by_release.passes`) at a load of --load or less.
Passes above --cap seconds are left out and counted: they landed kept work or ran a gate before their claim.
`waiting` is the tasks in a premise wait when the pass began (`queue_by_day.intervals`), without the one it launched.
The fit is seconds = a + b * waiting + c * load. A last fit adds a step at 2026-12-23T01:40Z, factory's move off
`cbd9b0bd`: what that step takes once waiting and load are given is the most a release or the date could explain.
"""
import argparse
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from by_release import passes, ts  # noqa: E402
from queue_by_day import intervals  # noqa: E402

MOVE = ts("2026-12-23T01:40:23Z")


def fit(columns: list, y: np.ndarray) -> tuple:
    x = np.column_stack([np.ones(len(y)), *columns])
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    left = y - x @ beta
    dof = len(y) - x.shape[1]
    se = np.sqrt(np.diag(np.linalg.inv(x.T @ x)) * (left @ left) / dof)
    return beta, se, 1 - (left @ left) / ((y - y.mean()) @ (y - y.mean()))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", type=Path)
    ap.add_argument("--since", default="2026-12-19")
    ap.add_argument("--load", type=float, default=30)
    ap.add_argument("--cap", type=float, default=600)
    a = ap.parse_args()
    cand, wait, _ = intervals(a.repository)
    rows = [p for p in passes(a.repository)[0] if f"{p['start']:%Y-%m-%d}" >= a.since and p["load"] <= a.load]
    kept = [p for p in rows if p["seconds"] <= a.cap]
    for p in kept:
        p["waiting"] = sum(s <= p["start"] < e and t != p["task"] for s, e, t in wait)
        p["candidates"] = sum(s <= p["start"] < e for s, e, _ in cand)
    print(f"{len(kept)} launching pass(es) at a load of {a.load:g} or less since {a.since}; "
          f"{len(rows) - len(kept)} above {a.cap:g} s left out")
    print("waiting tasks: passes; median s; median load; median candidates")
    for w in sorted({p["waiting"] for p in kept}):
        g = [p for p in kept if p["waiting"] == w]
        print(f"  {w}: {len(g):3}; {statistics.median(p['seconds'] for p in g):5.0f}; "
              f"{statistics.median(p['load'] for p in g):5.1f}; {statistics.median(p['candidates'] for p in g):4.0f}")
    print("day: passes; median s; mean waiting; mean candidates; mean load")
    for d in sorted({f"{p['start']:%m-%d}" for p in kept}):
        g = [p for p in kept if f"{p['start']:%m-%d}" == d]
        print(f"  {d}: {len(g):3}; {statistics.median(p['seconds'] for p in g):5.0f}; "
              + "; ".join(f"{statistics.mean(p[k] for p in g):4.1f}" for k in ("waiting", "candidates", "load")))
    y = np.array([p["seconds"] for p in kept])
    col = {k: np.array([float(p[k]) for p in kept]) for k in ("waiting", "candidates", "load")}
    col["after 12-23 01:40Z"] = np.array([float(p["start"] >= MOVE) for p in kept])
    for names in (["waiting", "load"], ["waiting", "candidates", "load"], ["waiting", "load", "after 12-23 01:40Z"],
                  ["load", "after 12-23 01:40Z"]):
        beta, se, r2 = fit([col[n] for n in names], y)
        print(f"fit R2 {r2:.2f}: constant {beta[0]:.1f}; "
              + "; ".join(f"{n} {b:.2f} (se {s:.2f})" for n, b, s in zip(names, beta[1:], se[1:])))


if __name__ == "__main__":
    main()
