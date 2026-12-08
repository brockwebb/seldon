import json
d = json.load(open('/tmp/sel189/markers.json'))
heavy = ['subprocess', 'python_m_cli', 'git_repo', 'graph_build', 'pipeline_run', 'nested_pytest',
         'encoder_model', 'network', 'kill_signal', 'sleep_timeout', 'neo4j']
pts = []
for f, nt, nl, h in d['rows']:
    if f in d['junit'] and 'pa001' not in f:
        sc = sum(1 for k in heavy if h[k])
        pts.append((f, sc, d['junit'][f][1], d['junit'][f][0]))
def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0]*len(v)
    i = 0
    while i < len(o):
        j = i
        while j+1 < len(o) and v[o[j+1]] == v[o[i]]: j += 1
        for k in range(i, j+1): r[o[k]] = (i+j)/2
        i = j+1
    return r
a = rank([p[1] for p in pts]); b = rank([p[2] for p in pts])
n = len(pts); ma = sum(a)/n; mb = sum(b)/n
cov = sum((x-ma)*(y-mb) for x, y in zip(a, b)); va = sum((x-ma)**2 for x in a); vb = sum((y-mb)**2 for y in b)
print('n files', n, 'spearman(marker score, file seconds)', round(cov/(va*vb)**0.5, 3))
tot = sum(p[2] for p in pts)
for s in range(0, 7):
    sel = [p for p in pts if p[1] == s]
    print('score', s, 'files', len(sel), 'tests', sum(p[3] for p in sel), 'sec', round(sum(p[2] for p in sel), 1),
          'share', round(sum(p[2] for p in sel)/tot, 3))
top10 = sorted(pts, key=lambda p: -p[1])[:10]
print('top10-by-marker seconds', round(sum(p[2] for p in top10), 1), round(sum(p[2] for p in top10)/tot, 3))
top10s = sorted(pts, key=lambda p: -p[2])[:10]
print('top10-by-seconds', [(p[0], p[1]) for p in top10s])
