"""SEL-183: re-measure Observed items 4 and 5 on this tree.

4: line counts and top-level definitions of the three dispatcher modules, and a crude count of top-level definitions
   that name no file, git, process, database or clock call (the coordinator's 'marker count', reproduced).
5: test files that import tests/dispatch_scaffold.py, by the month their file was first committed, against all new
   test files that month.
Usage: python growth.py <tree>
"""
import ast
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

tree = Path(sys.argv[1])
EFFECT = re.compile(r"subprocess|\bgit\(|_git\(|\.git\b|open\(|read_text|write_text|Path\(|\.exists\(|\.is_file\(|"
                    r"os\.|shutil|driver|session\(|database|time\.|datetime\.now|_now\(|_utcnow\(|Popen|run\(|"
                    r"append_events|read_events|_emit\(|click\.echo|mkdir|unlink|replace\(|stat\(")
for rel in ("seldon/core/dispatch.py", "seldon/commands/dispatch.py", "seldon/commands/dispatch_worktree.py"):
    src = (tree / rel).read_text(encoding="utf-8")
    mod = ast.parse(src)
    defs = [n for n in mod.body if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))]
    pure = [n for n in defs if not EFFECT.search(ast.get_source_segment(src, n) or "")]
    longest = sorted(((n.end_lineno - n.lineno + 1, n.name) for n in defs if isinstance(n, ast.FunctionDef)),
                     reverse=True)[:3]
    print(f"{rel}: {len(src.splitlines())} lines, {len(defs)} top-level definitions, {len(pure)} with no effect "
          f"marker; longest functions {longest}")


def first_commit_month(rel):
    r = subprocess.run(["git", "log", "--diff-filter=A", "--follow", "--format=%cs", "--", rel], cwd=tree,
                       capture_output=True, text=True, check=True)
    days = r.stdout.split()
    return days[-1][:7] if days else None


scaf, allnew = Counter(), Counter()
for p in sorted((tree / "tests").glob("test_*.py")):
    rel = str(p.relative_to(tree))
    m = first_commit_month(rel)
    if m is None:
        continue
    allnew[m] += 1
    if "dispatch_scaffold" in p.read_text(encoding="utf-8", errors="replace"):
        scaf[m] += 1
print("month | new test files | of them importing the scaffold | share")
for m in sorted(allnew):
    print(f"{m} | {allnew[m]} | {scaf[m]} | {scaf[m]/allnew[m]:.0%}")
print(f"total scaffold files: {sum(scaf.values())}")
