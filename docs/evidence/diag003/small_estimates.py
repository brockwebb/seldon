import json, collections
rows = json.load(open('/tmp/diag003/counterfactual_rows.json'))
small = [r for r in rows if r['pos'] in ('only', 'first') and r['est'] <= 60000]
print('launches with an estimate of 60,000 or under:', len(small), 'first', min(r['at'] for r in small)[:10], 'last', max(r['at'] for r in small)[:10])
by = collections.Counter((r['at'][:10], r['repo']) for r in small)
for k in sorted(by):
    print('  ', k, by[k])
print('outcomes:', collections.Counter(r['outcome'] for r in small))
for r in sorted(small, key=lambda r: r['at'])[-8:]:
    print('  ', r['at'][:16], r['repo'], r['src'][9:70], r['est'], r['tokens'], r['station'], r['outcome'])
hs = [r for r in rows if r['outcome'] == 'hard_stopped']
print('hard_stopped launches with a Part record:')
for r in sorted(hs, key=lambda r: r['at']):
    print('  ', r['at'][:16], r['repo'], r['src'][9:70], r['part'], r['est'], r['tokens'], r['station'])
