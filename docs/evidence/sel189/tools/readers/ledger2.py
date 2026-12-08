import json, statistics as st, collections
rows = []
for i, l in enumerate(open('/Users/brock/GitHub/squiddy/kit/ledger/passes.jsonl'), 1):
    if not l.strip():
        continue
    e = json.loads(l); p = e['payload']; runs = p['runs']
    n = sum(runs[0].get(k, 0) for k in ('passed', 'skipped', 'xfailed', 'failed', 'errors'))
    s = st.median(r['seconds'] for r in runs)
    rows.append(dict(line=i, day=e['ts'][:10], ts=e['ts'][:16], commit=p['commit'][:8], runs=len(runs),
                     passed=runs[0]['passed'], n=n, s=s, spt=s / n, ok=p['passed'], type=e['type']))
print('types', collections.Counter(r['type'] for r in rows))
print('| day | passes | collected (min-max) | passed (last) | seconds median (min-max) | s/test median (min-max) |')
print('|---|---:|---|---:|---|---|')
by = collections.OrderedDict()
for r in rows:
    by.setdefault(r['day'], []).append(r)
for d, v in by.items():
    ss = [x['s'] for x in v]; sp = [x['spt'] for x in v]; ns = [x['n'] for x in v]
    print(f"| {d} | {len(v)} | {min(ns):,}-{max(ns):,} | {v[-1]['passed']:,} | {st.median(ss):,.0f} ({min(ss):,.0f}-{max(ss):,.0f}) | {st.median(sp):.3f} ({min(sp):.3f}-{max(sp):.3f}) |")
phases = [('A 10-11..10-27, runs:3, PA-001 nested', 1, 25), ('B 10-29..11-15, runs:3 then 1, PA-001 nested', 26, 37),
          ('C 11-26..11-28, nested re-run gone (DN-062)', 38, 67), ('D 11-29..12-01', 68, 104), ('E 12-02..12-06', 105, 159)]
print()
print('| phase | ledger lines | passes | collected first-last | s/test median | s/test IQR | seconds median |')
print('|---|---|---:|---|---:|---|---:|')
for name, a, b in phases:
    v = [r for r in rows if a <= r['line'] <= b]
    sp = sorted(x['spt'] for x in v); q = st.quantiles(sp, n=4) if len(sp) > 1 else [sp[0]] * 3
    print(f"| {name} | {a}-{b} | {len(v)} | {v[0]['n']:,}-{v[-1]['n']:,} | {st.median(sp):.3f} | {q[0]:.3f}-{q[2]:.3f} | {st.median(x['s'] for x in v):,.0f} |")
# same collected count, spread
print()
cnt = collections.defaultdict(list)
for r in rows[37:]:
    cnt[r['n']].append(r['s'])
spread = sorted(((k, v) for k, v in cnt.items() if len(v) >= 4), key=lambda kv: -(max(kv[1]) - min(kv[1])))[:5]
for k, v in spread:
    print('collected', k, 'passes', len(v), 'seconds', min(v), '-', max(v), 'ratio', round(max(v) / min(v), 2))
