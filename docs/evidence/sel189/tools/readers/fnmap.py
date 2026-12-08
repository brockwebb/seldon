"""For each test function in a file: line, JUnit n and seconds, and the calls in its body."""
import ast, json, re, sys, collections
rows = json.load(open('/tmp/sel189/hb_rows.json'))
for name in sys.argv[1:]:
    rel = f"tests/{name}.py"
    src = open(f"/Users/brock/GitHub/hazbrief-mcp/{rel}", encoding="utf-8").read()
    tree = ast.parse(src)
    g = collections.defaultdict(list)
    for f, n, s, p in rows:
        if f == rel:
            g[re.sub(r'\[.*', '', n).split('@')[0]].append(s)
    print("===", rel)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            calls = set()
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call):
                    fn = sub.func
                    if isinstance(fn, ast.Name):
                        calls.add(fn.id)
                    elif isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
                        calls.add(f"{fn.value.id}.{fn.attr}")
            calls = sorted(c for c in calls if c not in {"len", "set", "sorted", "list", "dict", "any", "all", "next", "zip", "enumerate", "range", "str", "int", "float", "isinstance", "tuple", "print", "max", "min", "sum", "getattr", "round", "abs", "type", "bool", "repr"})
            v = g.get(node.name, [])
            print(f"{node.lineno}:{node.name} n={len(v)} s={sum(v):.1f} | {' '.join(calls)[:230]}")
