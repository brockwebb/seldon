"""SEL-264: on seldon's own tree, for every test file, how many test files import it (directly or through other modules
under `tests/`) and what the static read costs. Answers whether the import rule matters here and whether it is cheap
enough to run at every plan with a deletion. Read-only; no git writes.

Usage (from the repository root): python docs/evidence/deleted_test_file_readers/tools/seldon_importers.py
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from seldon.core import gate_reach as GR


def main() -> int:
    root = Path.cwd()
    files = subprocess.run(["git", "ls-files", "tests"], cwd=root, capture_output=True, text=True,
                           check=True).stdout.split()
    nodes = [f for f in files if f.endswith(".py") and (root / f).is_file()]
    tests = [f for f in nodes if Path(f).name.startswith("test_")]
    cache: dict = {}
    t0 = time.perf_counter()
    for f in nodes:  # parse every node once
        GR.importers_of(root, "tests/__never__.py", [f], cache)
    parse_s = time.perf_counter() - t0
    t1 = time.perf_counter()
    imported = {}
    for t in tests:
        reached, frontier = set(), [t]
        while frontier:
            q = frontier.pop()
            imp, bad = GR.importers_of(root, q, nodes, cache)
            for f in imp + bad:
                if f not in reached and f != t:
                    reached.add(f)
                    frontier.append(f)
        hit = sorted(r for r in reached if Path(r).name.startswith("test_"))
        if hit:
            imported[t] = hit
    walk_s = time.perf_counter() - t1
    unparsed = sorted(f for f, v in cache.items() if v is None)
    print(f"python files under tests/: {len(nodes)}; test files: {len(tests)}; unparsed: {len(unparsed)} {unparsed}")
    print(f"parse every file once: {parse_s:.2f} s; closure for every test file: {walk_s:.2f} s "
          f"({walk_s / max(len(tests), 1) * 1000:.1f} ms per deleted file)")
    print(f"test files that another test file imports: {len(imported)}")
    for t, hit in sorted(imported.items(), key=lambda kv: -len(kv[1])):
        print(f"  {t}: {len(hit)} importer(s): {', '.join(hit[:6])}{' ...' if len(hit) > 6 else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
