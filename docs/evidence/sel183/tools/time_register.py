"""SEL-183: time seldon's register read (qc.parallel_records) as a status pass makes it, unprofiled."""
import sys
import tempfile
import time
from pathlib import Path

from seldon.core import qc

with tempfile.TemporaryDirectory() as d:
    for n in range(3):
        t = time.perf_counter()
        recs = qc.parallel_records(Path(d), {})
        print(f"parallel_records run {n+1}: {time.perf_counter()-t:.2f} s, {len(recs)} records, root {qc.SELDON_ROOT}")
