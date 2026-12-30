"""Which code goes on when `get_neo4j_driver`'s graph cannot be read, and by which handler (SEL-371 Part A step 2).

Run from the repository root: `python docs/evidence/no_password_no_login/callers.py`. Static, by function name, so a
row is a place to read and not proof: it follows a call to any function of the same name one module names. Prints
(1) every direct call with the handlers around it, (2) every handler around a call that leads to one, for handlers that
catch a `ServiceUnavailable`.
"""
import ast
import pathlib
from collections import defaultdict

CATCHES = {"Exception", "BaseException", "BARE", "DriverError", "ServiceUnavailable", "DATABASE_UNAVAILABLE",
           "GqlError"}
#: Names too common to follow by name alone.
COMMON = {"get", "run", "main", "wrapper", "invoke", "read", "write", "render", "add", "load", "close", "append",
          "status", "go", "check", "apply", "commit", "plan", "call", "judge", "decide", "sweep", "_run", "_open"}

calls, sites = defaultdict(set), []
for f in sorted(pathlib.Path("seldon").rglob("*.py")):
    tree = ast.parse(f.read_text(encoding="utf-8"))
    parent = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        name = getattr(n.func, "id", None) or getattr(n.func, "attr", None)
        if not name:
            continue
        handlers, x, fn = [], n, None
        while x in parent:
            p = parent[x]
            if isinstance(p, ast.Try) and x in p.body and fn is None:
                handlers += [(h.lineno, ast.unparse(h.type) if h.type else "BARE") for h in p.handlers]
            if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn is None:
                fn = p.name
            x = p
        calls[fn].add(name)
        sites.append((str(f), n.lineno, fn, name, handlers))

leads = {"get_neo4j_driver"}
while True:
    more = {fn for fn, names in calls.items() if fn and fn not in COMMON and names & leads} - leads
    if not more:
        break
    leads |= more

print("## direct calls")
for f, line, fn, name, handlers in sites:
    if name == "get_neo4j_driver":
        print(f"{f}:{line} {fn}: {', '.join(t for _, t in handlers) or '-'}")
print("## handlers around a call that leads to one")
seen = set()
for f, line, fn, name, handlers in sites:
    for hline, kind in handlers:
        words = set(kind.replace("(", " ").replace(")", " ").replace(",", " ").replace(".", " ").split())
        if name in leads and words & CATCHES and (f, hline) not in seen:
            seen.add((f, hline))
            print(f"{f}:{hline} {fn}: except {kind}  (around {name}, line {line})")
