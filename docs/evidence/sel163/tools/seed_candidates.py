"""SEL-169 Part A step 4: pick in-process seed functions WITHOUT the reach table (so the table is not judged by itself).

SEL-041's rule (docs/evidence/sel041/testmon/tm_seeds.py): top-level functions in seldon/core and seldon/commands whose
name 1 to 3 test files mention, every Nth in sorted order. Prints `path:function n_files` for the chosen ones.
Usage: python seed_candidates.py <tree> <every> <count>
"""
import ast
import sys
from pathlib import Path

tree, every, count = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
tests = {p: p.read_text(encoding="utf-8", errors="replace") for p in (tree / "tests").glob("test_*.py")}
cands = []
for d in ("seldon/core", "seldon/commands"):
    for f in sorted((tree / d).glob("*.py")):
        try:
            mod = ast.parse(f.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in mod.body:
            if isinstance(node, ast.FunctionDef) and len(node.name) > 6 and not node.name.startswith("__"):
                n = sum(1 for t in tests.values() if node.name in t)
                if 1 <= n <= 3:
                    cands.append((str(f.relative_to(tree)), node.name, n))
print(f"{len(cands)} candidates", file=sys.stderr)
for c in cands[::every][:count]:
    print(f"{c[0]}:{c[1]} {c[2]}")
