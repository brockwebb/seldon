"""SEL-169: the reach table as an index, and the selection a change gets from it (shared by replay.py and seeds.py).

The table is `checkpoint.jsonl` from reach_run.py: per test file, the functions (`module path`, `qualname`) it
executed in its own process tree, with `<module>` for code outside any function body (it runs at import).

Selection for a change, as Part A proposes it (each rule is said again in the design note):
- a changed test file selects itself (AD-034-R31);
- `conftest.py`, the gate's configuration and `full_paths` make the plan full (AD-034-R32, unchanged);
- a changed `.py` line is mapped to the innermost function whose span (decorators to last line) holds it, in the
  version of the file that has the line (new side for added lines, old side for removed ones); the tests that
  executed that function are selected. A line outside every function is the file's `<module>` block: the tests that
  executed any of the file's module-level code are selected (in seldon, every test that imported the file). Blank and
  comment-only lines select nothing;
- a `.py` file the table has never seen (no test executed any of it) selects nothing by itself and is counted;
- any other path goes through today's declared slices; a path no slice names makes the plan full (R32).
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def load_table(ckpt: Path) -> dict:
    by_func: dict[tuple[str, str], set[str]] = {}
    units: dict[str, dict] = {}
    for line in ckpt.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        units[row["unit"]] = row   # the last row for a unit wins (a retried unit)
    for u, row in units.items():
        for f, quals in (row.get("reach") or {}).items():
            for q in quals:
                by_func.setdefault((f, q), set()).add(u)
    files = {f for f, _ in by_func}
    reads: dict[str, set[str]] = {}
    for u, row in units.items():
        for r in row.get("reads") or []:
            reads.setdefault(r.removeprefix("primary:"), set()).add(u)
    return {"units": units, "by_func": by_func, "files": files, "reads": reads}


def readers(table: dict, path: str) -> set[str]:
    """Test files whose process trees read `path`, or read/listed/stat'ed a directory above it (a glob, a walk)."""
    out = set(table["reads"].get(path, set()))
    parts = path.split("/")
    for i in range(1, len(parts)):
        out |= table["reads"].get("/".join(parts[:i]), set())
    return out


def change_spans(source: str) -> list[tuple[int, int, str]]:
    """(first line, last line, qualname) of every function, decorators included; innermost wins at lookup."""
    out = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return out

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = f"{prefix}{child.name}"
                first = min([child.lineno] + [d.lineno for d in child.decorator_list])
                out.append((first, child.end_lineno, q))
                walk(child, q + ".")
            elif isinstance(child, ast.ClassDef):
                walk(child, f"{prefix}{child.name}.")
            else:
                walk(child, prefix)
    walk(tree, "")
    return out


def qual_at(spans, line: int) -> str:
    best, width = "<module>", None
    for a, b, q in spans:
        if a <= line <= b and (width is None or b - a < width):
            best, width = q, b - a
    return best


def git(tree: Path, *args) -> str:
    return subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True, errors="replace").stdout


def show(tree: Path, rev: str, path: str) -> str | None:
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=tree, capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else None


def changed_quals(tree: Path, base: str, new: str, path: str) -> tuple[set[str], int]:
    """The qualnames a `.py` change touches, and the number of blank/comment-only changed lines left out."""
    diff = git(tree, "diff", "-U0", "--no-renames", base, new, "--", path)
    old_src, new_src = show(tree, base, path), show(tree, new, path)
    old_lines = (old_src or "").splitlines()
    new_lines = (new_src or "").splitlines()
    old_spans = change_spans(old_src) if old_src else []
    new_spans = change_spans(new_src) if new_src else []
    quals: set[str] = set()
    skipped = 0

    def trivial(text: str) -> bool:
        s = text.strip()
        return not s or s.startswith("#")

    for line in diff.splitlines():
        m = HUNK.match(line)
        if not m:
            continue
        o, ol, n, nl = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
        for i in range(o, o + ol):
            if 0 < i <= len(old_lines):
                if trivial(old_lines[i - 1]):
                    skipped += 1
                else:
                    quals.add(qual_at(old_spans, i))
        for i in range(n, n + nl):
            if 0 < i <= len(new_lines):
                if trivial(new_lines[i - 1]):
                    skipped += 1
                else:
                    quals.add(qual_at(new_spans, i))
    return quals, skipped


def select_for_quals(table: dict, path: str, quals: set[str]) -> tuple[set[str], list[str]]:
    """Tests that executed any of `quals` in `path`; and the qualnames that were module-level (wide)."""
    sel: set[str] = set()
    wide = []
    for q in quals:
        sel |= table["by_func"].get((path, q), set())
        if q == "<module>":
            wide.append(path)
    return sel, wide
