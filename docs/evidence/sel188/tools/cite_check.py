"""SEL-188R Part A step 3: check each row's cited rule function and file:line against the code, by `ast`.

Reading a row's citation:
- functions: every identifier named in the rule cell (inside backticks, dotted names by their last part, and bare
  identifiers holding an underscore) that is defined somewhere under seldon/ as a function, method or class;
- file: the first path in the line cell, else in the rule cell (`seldon/x.py`, `core/x.py`, `commands/x.py`, the
  dotted `core.dispatch.f` form, or the DW/CD/D abbreviations the first pass used); a path outside seldon/ (a script,
  a test helper, .gitignore) is checked only for existence and length;
- line: the number after the file, else the first `:NNN` in either cell.
Verdicts (one per row):
- `ok`: one named function is defined in the cited file (or, with no file cited, anywhere) and the cited line lies
  inside its span, +/- SLACK lines;
- `near`: a named function is in the cited file but the line is outside its span (corrected to its def line);
- `elsewhere`: no named function is in the cited file; the first is defined elsewhere (corrected to there);
- `no_line`: functions found, no line cited (filled in with the first's def line);
- `outside_ok` / `outside_bad`: the citation is a file outside seldon/ that exists with that line, or does not;
- `missing`: names are cited, none is defined under seldon/ (struck);
- `no_function`: the row names no function (a whole pass, a pin, a constant): nothing to check.

Usage: python cite_check.py <worktree> <all.json> > cite_check.json
"""
import ast
import collections
import json
import os
import re
import sys

SLACK = 15  # a decision line cited a few lines outside a def's span (a decorator, a helper right after) still cites it

wt, all_path = sys.argv[1:3]
defs = collections.defaultdict(list)
by_file = collections.defaultdict(lambda: collections.defaultdict(list))
for root, _, files in os.walk(os.path.join(wt, "seldon")):
    for f in files:
        if f.endswith(".py"):
            p = os.path.join(root, f)
            rel = os.path.relpath(p, wt)
            tree = ast.parse(open(p).read())
            for node in tree.body:  # module-level constants (a pinned set of spellings is cited as its rule)
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    for tgt in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                        if isinstance(tgt, ast.Name):
                            span = (rel, node.lineno, node.end_lineno)
                            defs[tgt.id].append(span)
                            by_file[rel][tgt.id].append(span)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    span = (rel, node.lineno, node.end_lineno)
                    defs[node.name].append(span)
                    by_file[rel][node.name].append(span)

ABBR = {"DW": "seldon/commands/dispatch_worktree.py", "CD": "seldon/commands/dispatch.py",
        "D": "seldon/core/dispatch.py"}
PATH_RE = re.compile(r"((?:seldon/|scripts/|tests/)?[\w/]*\w\.(?:py|sh)|\.gitignore)(?::(\d+))?")
DOTTED_RE = re.compile(r"\b(core|commands)\.(\w+)\.\w+")


def cited(row):
    path = line = None
    for cell in (row.get("line") or "", row.get("rule") or ""):
        m = re.search(r"\b(DW|CD|D):(\d+)", cell)
        if m:
            return ABBR[m.group(1)], int(m.group(2))
        for m in PATH_RE.finditer(cell):
            p = m.group(1)
            if p.startswith(("core/", "commands/")):
                p = "seldon/" + p
            elif not p.startswith(("seldon/", "scripts/", "tests/", ".gitignore")):
                if os.path.exists(os.path.join(wt, "seldon", p)):
                    p = "seldon/" + p
                else:
                    continue
            path, line = p, int(m.group(2)) if m.group(2) else None
            break
        if path:
            break
        m = DOTTED_RE.search(cell)
        if m:
            path = f"seldon/{m.group(1)}/{m.group(2)}.py"
            break
    if line is None:
        for cell in (row.get("line") or "", row.get("rule") or ""):
            m = re.search(r"(?<![\w/.]):(\d+)|\.py:(\d+)", cell)
            if m:
                line = int(m.group(1) or m.group(2))
                break
    return path, line


def all_pairs(row):
    """Every (seldon path, line) the cells name: `a.py:1,2` and `a.py:1-3; b.py:4` both count, as does a bare `:N`
    after a path in the same cell."""
    pairs = []
    for cell in (row.get("line") or "", row.get("rule") or ""):
        cur = None
        for m in re.finditer(r"((?:seldon/)?(?:core/|commands/)?[\w/]*\w\.py)|(?<![\w])(DW|CD|D)?:(\d+)(?:[-,](\d+))*", cell):
            if m.group(1):
                p = m.group(1)
                cur = p if p.startswith("seldon/") else ("seldon/" + p if os.path.exists(os.path.join(wt, "seldon", p)) else p)
            elif m.group(3):
                path = ABBR[m.group(2)] if m.group(2) else cur
                if path:
                    pairs.append((path, int(m.group(3))))
        for extra in re.findall(r"\.py:\d+(?:-\d+)?((?:,\s*\d+)+)", cell):
            for n in re.findall(r"\d+", extra):
                if cur:
                    pairs.append((cur, int(n)))
    return pairs


def names(rule):
    rule = rule or ""
    out = []
    for chunk in re.findall(r"`([^`]+)`", rule):
        for ident in re.findall(r"[A-Za-z_]\w*", chunk.split("(")[0]):
            out.append(ident)
    for dotted in re.findall(r"\b[A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)+", rule):
        out.append(dotted.split(".")[-1])
    for ident in re.findall(r"\b[A-Za-z_]\w*_\w*\b|\b[A-Z][a-z]+[A-Z]\w*\b|\b[A-Z][A-Z_]{3,}\b", rule):
        out.append(ident)
    bare = rule.strip().split()
    if bare and re.fullmatch(r"[A-Za-z_]\w*", bare[0]):
        out.append(bare[0])
    seen = []
    for n in out:
        if n in defs and n not in seen and n not in ("py", "core", "commands", "seldon"):
            seen.append(n)
    return seen, bool(out)


rows = json.load(open(all_path))
res = []
for r in rows:
    path, line = cited(r)
    ns, named_any = names(r["rule"])
    verdict = fix = None
    if path and not path.startswith("seldon/"):
        full = os.path.join(wt, path)
        ok = os.path.exists(full) and (line is None or line <= sum(1 for _ in open(full, errors="replace")))
        verdict = "outside_ok" if ok else "outside_bad"
    elif not ns:
        verdict = "missing" if named_any and r["rule"].strip() not in ("", "-") else "no_function"
    else:
        spans = [(n, s) for n in ns for s in (by_file[path][n] if path else defs[n])]
        inside = [x for x in spans if line is not None and x[1][1] - SLACK <= line <= x[1][2] + SLACK]
        if not inside:
            for pp, ll in all_pairs(r):
                for n in ns:
                    for sp in by_file[pp].get(n, []):
                        if sp[1] - SLACK <= ll <= sp[2] + SLACK:
                            inside.append((n, sp))
        if inside:
            verdict = "ok"
        elif spans and line is None:
            verdict, fix = "no_line", f"{spans[0][1][0]}:{spans[0][1][1]}"
        elif spans:
            verdict, fix = "near", f"{spans[0][1][0]}:{spans[0][1][1]}"
        else:
            verdict, fix = "elsewhere", f"{defs[ns[0]][0][0]}:{defs[ns[0]][0][1]} ({ns[0]})"
    enclosing = None
    if verdict in ("near", "elsewhere", "missing") and path and path.startswith("seldon/") and line:
        best = None
        for n, spans in by_file[path].items():
            for sp in spans:
                if sp[1] <= line <= sp[2] and (best is None or sp[2] - sp[1] < best[2] - best[1]):
                    best = (n, sp[1], sp[2])
        enclosing = f"{path}:{line} lies in {best[0]} ({best[1]}-{best[2]})" if best else f"{path}:{line} is in no def"
    res.append({"enclosing": enclosing, "id": r["id"], "rule": r["rule"], "line": r["line"], "cited_path": path, "cited_line": line,
                "names_found": ns, "verdict": verdict, "fix": fix})
json.dump(res, sys.stdout, indent=1)
