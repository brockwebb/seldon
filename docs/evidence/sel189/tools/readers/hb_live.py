import json, re, collections
rows = json.load(open('/tmp/sel189/hb_rows.json')); per = json.load(open('/tmp/sel189/hb_reach2.json'))
prim = {(r[0], r[1]): r[5] for r in per}
step = collections.Counter(); stepn = collections.Counter()
for f, n, s, p in rows:
    fn = re.sub(r'\[.*', '', n).split('@')[0]
    k = prim.get((f, fn))
    step[(k, p)] += s; stepn[(k, p)] += 1
for k in ['live', 'chrome', 'fresh', 'subproc', 'threat', 'rederive', 'store_r', 'store_b', 'none']:
    print(k, {p: (stepn[(k, p)], round(step[(k, p)])) for p in ('p45225', 'p59269')})
print('step totals', {p: round(sum(s for f, n, s, q in rows if q == p)) for p in ('p45225', 'p59269')})
cls = {}
for line in open('/tmp/sel189/job2.md'):
    m = re.match(r'\| \d+ \| `(test_[^`]+)` \| \d+ \| [\d.]+ \| (R1|R2|W) \|', line)
    if m: cls[m.group(1)] = m.group(2)
agg = collections.defaultdict(lambda: [0, 0.0]); files = collections.defaultdict(set)
for r in per:
    if r[5] == 'live':
        c = cls.get(r[1], '(not in top 10)')
        agg[c][0] += r[2]; agg[c][1] += r[3]; files[c].add(r[0])
for c, v in agg.items():
    print('live', c, v[0], round(v[1]), sorted(files[c]))
