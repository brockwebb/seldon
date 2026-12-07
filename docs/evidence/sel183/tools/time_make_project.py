"""SEL-183: time tests/dispatch_scaffold.make_project alone (no database, no pass), five times."""
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, sys.argv[1])
os.chdir(sys.argv[1])
from tests.dispatch_scaffold import make_project  # noqa: E402

ts = []
for _ in range(5):
    with tempfile.TemporaryDirectory() as d:
        t = time.perf_counter()
        make_project(Path(d))
        ts.append(time.perf_counter() - t)
print("make_project seconds:", ", ".join(f"{x:.2f}" for x in ts), f"median {statistics.median(ts):.2f}")
