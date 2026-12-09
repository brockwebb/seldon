import json, statistics
rows = json.load(open('/tmp/diag003/counterfactual_rows.json'))
only = [r for r in rows if r['pos'] == 'only']
for lo, hi in ((0, 60001), (60001, 131001), (131001, 300001), (300001, 10**9)):
    g = [r for r in only if lo <= r['est'] < hi]
    print(f'one part_complete in the launch, estimate {lo:,}..{hi-1:,}: n {len(g)}, below 0.8: {sum(1 for r in g if r["station"] < 0.8)}, median tokens {round(statistics.median([r["tokens"] for r in g])) if g else None}')
first = [r for r in rows if r['pos'] == 'first']
for lo, hi in ((0, 60001), (60001, 131001), (131001, 300001), (300001, 10**9)):
    g = [r for r in first if lo <= r['share'] * r['est'] < hi]
    print(f'first of several, planned tokens for the Part {lo:,}..{hi-1:,}: n {len(g)}, below 0.8: {sum(1 for r in g if r["station"] < 0.8)}, by status-date rule: {sum(1 for r in g if r["status"] < 0.8)}, median tokens at the reading {round(statistics.median([r["tokens"] for r in g])) if g else None}')
# tokens at the first part_complete of any launch
f = sorted(r['tokens'] for r in rows if r['pos'] in ('first', 'only'))
print('tokens at a launch\'s first part_complete: n', len(f), 'p5', f[int(0.05 * len(f))], 'p25', f[int(0.25 * len(f))], 'median', f[len(f) // 2], 'min', f[0])
# final reading per launch: last row
last = [r for r in rows if r['pos'] in ('last', 'only')]
v = sorted(r['station'] for r in last)
print('final reading of a launch: n', len(v), 'below 0.8:', sum(1 for x in v if x < 0.8), 'below 1.0:', sum(1 for x in v if x < 1.0), 'median', v[len(v) // 2], 'p5', v[int(0.05 * len(v))])
# by week: below-0.8 readings (station rule) and those read
import collections
from datetime import datetime
wk = collections.Counter(); rd = collections.Counter(); allw = collections.Counter()
for r in rows:
    y, w, _ = datetime.fromisoformat(r['at'].replace('Z', '+00:00')).isocalendar()
    k = f'{y}-W{w:02d}'
    allw[k] += 1
    if r['station'] < 0.8:
        wk[k] += 1
        if r['read']:
            rd[k] += 1
for k in sorted(allw):
    print(k, 'Part readings computable', allw[k], 'below 0.8', wk[k], 'of them read', rd[k])
