"""Store-primary tests: per (key type, brief id) the charged seconds across modules,
the largest single charge (~ the one computation), and the rest (~ lock waits)."""
import json, re, collections, os
rows = json.load(open('/tmp/sel189/hb_rows.json'))
per = json.load(open('/tmp/sel189/hb_reach2.json'))
prim = {(r[0], r[1]): r[5] for r in per}
ids = sorted(os.listdir('/Users/brock/GitHub/hazbrief-mcp/docs/briefs'))
charges = collections.defaultdict(list)
nonparam = collections.Counter()
for f, n, s, p in rows:
    fn = re.sub(r'\[.*', '', n).split('@')[0]
    k = prim.get((f, fn))
    if k not in ('store_r', 'store_b'):
        continue
    m = re.search(r'\[(.+)\]', n)
    sid = m.group(1) if m and m.group(1) in ids else None
    if sid is None:
        nonparam[k] += s
        continue
    charges[(k, sid)].append((s, f))
tot_max = collections.Counter(); tot_all = collections.Counter(); tot_gt1 = collections.Counter(); mods_gt5 = collections.Counter()
for (k, sid), v in charges.items():
    v.sort(reverse=True)
    tot_max[k] += v[0][0]; tot_all[k] += sum(s for s, _ in v)
    tot_gt1[k] += sum(s for s, _ in v if s > 1)
    mods_gt5[k] += sum(1 for s, _ in v if s > 5)
for k in ('store_r', 'store_b'):
    print(k, 'param-by-sid seconds', round(tot_all[k]), 'sum of per-sid max', round(tot_max[k]),
          'charges>5s', mods_gt5[k], 'non-param', round(nonparam[k]))
for sid in ids[:29]:
    v = charges.get(('store_r', sid), []); w = charges.get(('store_b', sid), [])
    print(f"{sid:40s} replayed: {[round(s) for s,_ in v if s>5]}  brief: {[round(s) for s,_ in w if s>5]}")
