"""SEL-171: per test file test-seconds from a whole-suite junit, summed by SEL-169's own `replay.junit_seconds`.

Usage: python test_seconds.py <junit.xml> <out .json>
Written once from SEL-169's junit of 2026-12-06 (`/tmp/sel169/full.junit.xml`, the gate's whole suite at `-n 6`), so
the replay is reproducible after the scratch directory is gone.
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("replay", HERE.parents[1] / "sel163" / "tools" / "replay.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
junit, out = Path(sys.argv[1]), Path(sys.argv[2])
per, wall, n = R.junit_seconds(junit)
out.write_text(json.dumps({"source": f"{junit} summed per test file by docs/evidence/sel163/tools/replay.py "
                                     f"junit_seconds", "junit_wall_s": wall, "junit_tests": n,
                           "per_file": {k: round(v, 3) for k, v in sorted(per.items())}}, indent=1) + "\n",
               encoding="utf-8")
print(len(per), round(sum(per.values()), 1), wall)
