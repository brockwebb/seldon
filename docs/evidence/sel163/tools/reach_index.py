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
    lists: dict[str, set[str]] = {}
    for u, row in units.items():
        for r in row.get("reads") or []:
            reads.setdefault(r.removeprefix("primary:"), set()).add(u)
        for r in row.get("lists") or []:
            lists.setdefault(r.removeprefix("primary:"), set()).add(u)
    return {"units": units, "by_func": by_func, "files": files, "reads": reads, "lists": lists}


def readers(table: dict, path: str) -> set[str]:
    """Test files whose process trees opened `path` (or named it to a child), or listed a directory above it (a glob,
    a walk). Rows from reads_rebuild.py; stats are not reads."""
    out = set(table["reads"].get(path, set()))
    parts = path.split("/")
    for i in range(1, len(parts)):
        out |= table["lists"].get("/".join(parts[:i]), set())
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


def _start(node) -> int:
    return min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])


def _bound(node) -> set[str]:
    """Names a statement binds (assignment targets, imports, defs), anywhere inside it."""
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                out.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
    return out


def module_names(source: str | None, line: int) -> tuple[set[str], bool]:
    """For a changed line outside every function: the names its statement binds, and whether the statement is a
    side effect at import (a bare call, a loop) whose reach cannot be named. NameRTS's global-variable nodes
    (pyrts2026names p.1) at statement granularity."""
    if not source:
        return set(), False
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set(), True
    for i, stmt in enumerate(tree.body):
        if not (_start(stmt) <= line <= stmt.end_lineno):
            continue
        if isinstance(stmt, ast.ClassDef):
            names = {stmt.name}
            for sub in stmt.body:
                if _start(sub) <= line <= sub.end_lineno and not isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    names |= _bound(sub)
            return names, False
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
            return ({"__doc__"} if i == 0 else set()), False
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            return set(), True   # a compiler directive changes how the whole module is compiled
        if isinstance(stmt, (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign, ast.AugAssign, ast.If, ast.Try,
                             ast.With)):
            return _bound(stmt), False
        return _bound(stmt), True
    return set(), False


def name_index(table: dict, clone: Path) -> dict:
    """name -> the (file, qualname) functions whose body loads it; name -> files whose module-level code loads it."""
    funcs: dict[str, set[tuple[str, str]]] = {}
    modlevel: dict[str, set[str]] = {}
    classes: dict[tuple[str, str], set[tuple[str, str]]] = {}
    stmts: dict[str, list[tuple[set[str], set[str]]]] = {}
    imports: dict[str, set[str]] = {}
    for f in sorted(table["files"]):
        try:
            tree = ast.parse((clone / f).read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue

        def loads(node) -> set[str]:
            out = set()
            for n in ast.walk(node):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                    out.add(n.id)
                elif isinstance(n, ast.Attribute):
                    out.add(n.attr)
            return out

        def walk(node, prefix, cls):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    q = f"{prefix}{child.name}"
                    for nm in loads(child):
                        funcs.setdefault(nm, set()).add((f, q))
                    if cls:
                        classes.setdefault((f, cls), set()).add((f, q))
                    walk(child, q + ".", None)
                elif isinstance(child, ast.ClassDef):
                    walk(child, f"{prefix}{child.name}.", child.name if not prefix else None)
                else:
                    walk(child, prefix, cls)
        walk(tree, "", None)
        imp = imports.setdefault(f, set())
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                imp |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                imp.add(n.module)
                imp |= {f"{n.module}.{a.name}" for a in n.names}
        for stmt in tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if isinstance(stmt, ast.ClassDef):
                body = [s for s in stmt.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))]
                nodes = body + list(stmt.bases) + list(stmt.decorator_list)
            else:
                nodes = [stmt]
            used = set()
            for nd in nodes:
                used |= loads(nd)
            for nm in used:
                modlevel.setdefault(nm, set()).add(f)
            stmts.setdefault(f, []).append((used, _bound(stmt)))
    return {"funcs": funcs, "modlevel": modlevel, "classes": classes, "stmts": stmts, "imports": imports}


def dotted(path: str) -> str:
    mod = path[:-3].replace("/", ".")
    return mod[: -len(".__init__")] if mod.endswith(".__init__") else mod


def sees(nidx: dict, user: str, path: str) -> bool:
    """Whether names bound in `path` can be used in `user`: the same file, or a file that imports it."""
    return user == path or dotted(path) in nidx["imports"].get(user, ())


def select_for_names(table: dict, nidx: dict, path: str, names: set[str]) -> tuple[set[str], list[str]]:
    """Tests that executed a function loading any of `names`, or a method of a changed class; and the files whose
    module-level code loads one of them (their importers are selected: the name is used at import). A name is looked
    up only in the defining file and in files that import it (a binding is per module namespace).
    Any module-level change also selects the cheapest test file that runs the module's import-time block (the caller
    passes `cheapest`), so a change that breaks the import itself is run once."""
    sel: set[str] = set()
    wide = []
    names = set(names)
    # A module-level statement of the same file that loads a changed name changes the names it binds too (a table
    # built from a changed constant): follow that to a fixpoint before looking names up.
    grew = True
    while grew:
        grew = False
        for used, bound in nidx["stmts"].get(path, ()):
            if used & names and not bound <= names:
                names |= bound
                grew = True
    for nm in names:
        for key in nidx["funcs"].get(nm, ()):
            if sees(nidx, key[0], path):
                sel |= table["by_func"].get(key, set())
        for key in nidx["classes"].get((path, nm), ()):
            sel |= table["by_func"].get(key, set())
        for f in nidx["modlevel"].get(nm, ()):
            if f == path or not sees(nidx, f, path):
                continue   # the defining module's own statements are followed above; a file that cannot see it, out
            sel |= table["by_func"].get((f, "<module>"), set())
            wide.append(f)
    return sel, wide


def changed_detail(tree: Path, base: str, new: str, path: str) -> dict:
    """`changed_quals` and, for the lines outside every function, the names their statements bind and whether any is
    an unnamed side effect at import."""
    quals, skipped = changed_quals(tree, base, new, path)
    names: set[str] = set()
    side = False
    if "<module>" in quals:
        diff = git(tree, "diff", "-U0", "--no-renames", base, new, "--", path)
        old_src, new_src = show(tree, base, path), show(tree, new, path)
        old_spans = change_spans(old_src) if old_src else []
        new_spans = change_spans(new_src) if new_src else []
        old_lines, new_lines = (old_src or "").splitlines(), (new_src or "").splitlines()
        for line in diff.splitlines():
            m = HUNK.match(line)
            if not m:
                continue
            o, ol, n, nl = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
            for src, spans, lines_, rng in ((old_src, old_spans, old_lines, range(o, o + ol)),
                                            (new_src, new_spans, new_lines, range(n, n + nl))):
                for i in rng:
                    if not (0 < i <= len(lines_)) or not lines_[i - 1].strip() or lines_[i - 1].strip().startswith("#"):
                        continue
                    if qual_at(spans, i) != "<module>":
                        continue
                    nm, se = module_names(src, i)
                    names |= nm
                    side = side or se
    return {"quals": quals, "skipped": skipped, "names": names, "side_effect": side}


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
