import re, json
from pathlib import Path
T = Path('/Users/brock/GitHub/squiddy/tests')
d = json.load(open('/tmp/sel189/markers.json'))
X = {
 'factory_run': r'''\bfy\.run\(|\bfactory\.run\(|\bfy\.main\(''',
 'library_real_graph': r'''make_ctx\(\s*["']graphs/library|graphs["']\s*/\s*["']library|load_graph\([^)]*library''',
 'kitpass_record_pass': r'''kitpass\.record_pass\(|record_pass\(''',
 'write_graph_scaffold': r'''write_graph\(''',
}
res = {}
for k, v in X.items():
    c = re.compile(v); fs = []; nt = 0; calls = 0
    for p in sorted(T.rglob('test_*.py')):
        if '__pycache__' in p.parts: continue
        s = p.read_text(errors='replace'); h = len(c.findall(s))
        if h:
            fs.append(str(p.relative_to(T.parent))); calls += h
            nt += len(re.findall(r'^\s*def test_', s, re.M))
    res[k] = (len(fs), nt, calls)
    print(f'{k:22s} files={len(fs):3d} tests={nt:4d} call_sites={calls}')
d['extra'] = {'markers': X, 'counts': res}
json.dump(d, open('/tmp/sel189/markers.json', 'w'))
