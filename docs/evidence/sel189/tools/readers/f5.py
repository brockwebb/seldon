import ast, sys, json
by = json.load(open('/tmp/sel189/per_test.json'))
for f in sys.argv[1:]:
    path = '/Users/brock/GitHub/factory/tests/' + f
    src = open(path).read()
    tree = ast.parse(src)
    times = {}
    for t, n in by.get('tests/' + f, []):
        base = n.split('[')[0]
        times.setdefault(base, []).append(t)
    helpers = {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith('test_')}
    print('=====', f)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
            calls = []
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call):
                    s = ast.unparse(sub.func)
                    if s.split('.')[0] in ('assert', 'len', 'set', 'sorted', 'str', 'list', 'dict', 'any', 'all', 'range', 'int', 'float', 'json', 'yaml', 'tmp_path', 'Path', 'pytest', 'p', 'r', 'monkeypatch', 'out', 'text', 'h', 'isinstance', 'zip', 'next', 're'):
                        continue
                    if s.endswith(('.read_text', '.write_text', '.mkdir', '.exists', '.split', '.splitlines', '.strip', '.get', '.items', '.append', '.join', '.read', '.wait', '.startswith', '.replace', '.is_file', '.keys', '.values', '.lower', '.endswith')):
                        continue
                    calls.append(s)
            seen = []
            for c in calls:
                if c not in seen:
                    seen.append(c)
            fx = [a.arg for a in node.args.args]
            ts = times.get(node.name, [])
            print(f'{node.lineno} {node.name} n={len(ts)} s={sum(ts):.2f} fx={fx} calls={seen[:14]}')
