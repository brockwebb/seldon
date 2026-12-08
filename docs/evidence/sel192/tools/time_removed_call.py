"""SEL-192: what one removed asking costs, timed directly in a process shaped like the test process (seldon's dispatch
command, neo4j and pytest imported), not through the shim. Times `worktree.primary_checkout(path)` outside a pass (one
git call each) and inside a pass (memory after the first), interleaved, N rounds.
Usage: python time_removed_call.py <repo path> [N]
"""
import os
import statistics
import sys
import time

import neo4j  # noqa: F401  (imported for the process's size, as in the test process)
import pytest  # noqa: F401

from seldon.commands import dispatch as _cd  # noqa: F401
from seldon.core import workspace_port as WP
from seldon.core import worktree as WT

repo, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 300
git_s, mem_s = [], []
with WP.pass_scope():
    WT.primary_checkout(repo)
for _ in range(n):
    t = time.perf_counter()
    WT.primary_checkout(repo)
    git_s.append(time.perf_counter() - t)
    with WP.pass_scope():
        WT.primary_checkout(repo)
        t = time.perf_counter()
        WT.primary_checkout(repo)
        mem_s.append(time.perf_counter() - t)
q = statistics.quantiles(git_s, n=10)
print(f"primary_checkout outside a pass (one git call): n={n} median {statistics.median(git_s) * 1000:.1f} ms, "
      f"p10 {q[0] * 1000:.1f} ms, p90 {q[-1] * 1000:.1f} ms; inside a pass, remembered: median "
      f"{statistics.median(mem_s) * 1e6:.0f} us; load {os.getloadavg()[0]:.1f}")
