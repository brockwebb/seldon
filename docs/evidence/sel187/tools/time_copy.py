"""SEL-187 step 4: a copied project against a built one, five runs each (SEL-183's `time_make_project.py`, extended).

Built: `tests.dispatch_scaffold.build_project` (today's build). Copied: `make_project` after the template exists; the
template's own build, paid once per process, is timed and printed apart. Runs alternate built and copied, so load moves
both alike. No database and no pass.

Usage: python time_copy.py <tree>
"""
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, sys.argv[1])
os.chdir(sys.argv[1])
from tests import dispatch_scaffold as S  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    t = time.perf_counter()
    S.make_project(Path(d) / "warm")
    print(f"template build plus the first copy (once per process): {time.perf_counter() - t:.2f} s")
built, copied = [], []
for _ in range(5):
    for fn, out in ((S.build_project, built), (S.make_project, copied)):
        with tempfile.TemporaryDirectory() as d:
            t = time.perf_counter()
            fn(Path(d))
            out.append(time.perf_counter() - t)
for name, ts in (("built", built), ("copied", copied)):
    print(f"{name} seconds: {', '.join(f'{x:.3f}' for x in ts)} median {statistics.median(ts):.3f}")
print(f"load average: {os.getloadavg()[0]:.1f}")
