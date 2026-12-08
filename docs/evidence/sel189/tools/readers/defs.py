import ast, sys
for name in sys.argv[1:]:
    p = f'/Users/brock/GitHub/factory/scripts/{name}.py'
    t = ast.parse(open(p).read())
    out = []
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.append(f'{n.name}:{n.lineno}-{n.end_lineno}')
    print('==', name, ' '.join(out))
