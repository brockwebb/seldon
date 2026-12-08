"""SEL-187: where a copy's time goes (cProfile over 20 copies after the template exists), by function, top 25.

Usage: python profile_copy.py <tree>
"""
import cProfile
import os
import pstats
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, sys.argv[1])
os.chdir(sys.argv[1])
from tests import dispatch_scaffold as S  # noqa: E402

root = Path(tempfile.mkdtemp())
S.make_project(root / "warm")
prof = cProfile.Profile()
prof.enable()
for i in range(20):
    S.make_project(root / f"c{i}")
prof.disable()
pstats.Stats(prof).sort_stats("cumulative").print_stats(25)
print(f"load average: {os.getloadavg()[0]:.1f}")
