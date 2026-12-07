"""SEL-172: what the child-tree hook adds to each Python child's start-up. Median of N interleaved runs of
`python -c pass`, with and without the hook directory first on PYTHONPATH (sensor on), wall time per start.

Usage: python startup_cost.py <tree> [N]
"""
from __future__ import annotations

import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def main(tree: Path, n: int) -> int:
    hook = tree / "tests" / "sel172_child_tree"
    log = Path(tempfile.mkdtemp(prefix="sel172-cost-")) / "log.jsonl"
    base = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    with_hook = {**base, "PYTHONPATH": str(hook), "SELDON_TEST_TREE": str(tree), "SELDON_TEST_IMPORT_LOG": str(log),
                 "SELDON_TEST_INSTALLED": "/nonexistent-installed"}
    times = {"without": [], "with": []}
    for _ in range(n):
        for name, env in (("without", base), ("with", with_hook)):
            t0 = time.perf_counter()
            subprocess.run([sys.executable, "-c", "pass"], env=env, check=True)
            times[name].append(time.perf_counter() - t0)
    for name, xs in times.items():
        print(f"{name:8} median {statistics.median(xs) * 1000:.1f} ms  (n={n}, min {min(xs) * 1000:.1f} ms)")
    print(f"added    median {(statistics.median(times['with']) - statistics.median(times['without'])) * 1000:.1f} ms"
          f" per Python child start")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), int(sys.argv[2]) if len(sys.argv) > 2 else 40))
