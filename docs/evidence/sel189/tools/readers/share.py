import re, json
from pathlib import Path
T = Path('/Users/brock/GitHub/squiddy/tests')
d = json.load(open('/tmp/sel189/markers.json'))
J = {k: v for k, v in d['junit'].items() if 'pa001' not in k}
tot = sum(v[1] for v in J.values()); ntot = sum(v[0] for v in J.values())
allm = dict(d['markers']); allm.update(d['extra']['markers'])
print(f'junit (SQ-141, 958cc89d, contended), excl. PA-001: {ntot} tests {tot:.1f} s')
print('| marker | files in junit | tests | seconds | share | s/test |')
for k, v in allm.items():
    c = re.compile(v); fs = []
    for f in J:
        p = T.parent / f
        if p.exists() and c.search(p.read_text(errors='replace')): fs.append(f)
    s = sum(J[f][1] for f in fs); n = sum(J[f][0] for f in fs)
    print(f'| {k} | {len(fs)} | {n} | {s:.1f} | {s/tot:.1%} | {s/max(n,1):.3f} |')
