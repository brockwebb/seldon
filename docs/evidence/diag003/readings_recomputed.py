"""Read-only. Two questions, answered from the event stores alone:

1. When is the CPI reading (a `milestone`) taken at all? For every launch that wrote a `part_complete`: was a
   milestone written, did its Stop gate ever say `block`, and how long from the first `stop_gate` to the finish.
2. What would the reading have said at every Part of every launch, by the station's rule (earned = the shares of the
   Parts up to this one in the order written; actual = tokens at this Part over the launch's declared estimate), and
   by a status-date rule (earned = the shares of every Part whose `part_complete` carries a token reading no higher
   than this one's plus 1%).
"""
import json, sys, statistics
from datetime import datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from stores import load, REPOS

def dt(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))

L = []   # one per launch
for repo in REPOS:
    evs, bad, path = load(repo)
    cur = {}
    for e in evs:
        p = e.get('payload') or {}
        t = e.get('event_type')
        tid = p.get('task_id')
        if t == 'dispatch_launched':
            c4 = ((p.get('criteria') or {}).get('c4') or {})
            cur[tid] = {'repo': repo, 'tid': tid, 'src': p.get('source_file'), 'at': e.get('timestamp'),
                        'estimate': c4.get('declared_tokens'), 'pc': [], 'ms': [], 'sg': [], 'fin': None, 'hud': [],
                        'worktree': 'mode' in p or 'branch' in p}
            L.append(cur[tid])
        elif tid in cur:
            T = cur[tid]
            if t == 'part_complete':
                T['pc'].append({'part': p.get('part'), 'tokens': p.get('tokens'), 'share': p.get('planned_share'), 'at': e.get('timestamp'), 'line': e['_line']})
            elif t == 'milestone':
                T['ms'].append({'part': p.get('part'), 'cpi': p.get('cpi'), 'at': e.get('timestamp'), 'line': e['_line']})
            elif t == 'stop_gate':
                T['sg'].append({'verdict': p.get('verdict'), 'at': e.get('timestamp')})
            elif t == 'huddle' and p.get('opened_by') == 'cpi':
                T['hud'].append(p.get('part'))
            elif t == 'dispatch_finished' and T['fin'] is None:
                T['fin'] = {'outcome': p.get('outcome'), 'at': e.get('timestamp'), 'spend': p.get('spend')}

withpc = [T for T in L if T['pc']]
print('launches', len(L), 'with part_complete', len(withpc), 'with milestone', sum(1 for T in withpc if T['ms']))

# 1. when is the reading taken
def klass(T):
    blocked = any(s['verdict'] == 'block' for s in T['sg'])
    return 'gate blocked at least once' if blocked else ('gate passed first time' if T['sg'] else 'no stop_gate record')
tab = {}
for T in withpc:
    k = (klass(T), 'milestone' if T['ms'] else 'no milestone')
    tab[k] = tab.get(k, 0) + 1
print('1. reading taken, by what the Stop gate did:')
for k in sorted(tab):
    print('   ', k, tab[k])
# seconds from first stop_gate to finish
for label, sel in (('milestone', [T for T in withpc if T['ms']]), ('no milestone', [T for T in withpc if not T['ms']])):
    d = [(dt(T['fin']['at']) - dt(T['sg'][0]['at'])).total_seconds() for T in sel if T['sg'] and T['fin']]
    if d:
        q = statistics.quantiles(d, n=4)
        print('    first stop_gate to finish,', label, 'n', len(d), 'median s', round(statistics.median(d)), 'quartiles', [round(x) for x in q], 'share over 300 s', round(sum(1 for x in d if x > 300) / len(d), 3))
# milestones written after the finish
after = sum(1 for T in withpc for m in T['ms'] if T['fin'] and m['at'] > T['fin']['at'])
print('    milestones written after their launch finished:', after, 'of', sum(len(T['ms']) for T in withpc))
# by era
for label, lo, hi in (('before 2026-10-18 (station ran the checks)', '2026-10-01', '2026-10-18'), ('2026-10-18 on (reading waits for the Stop gate)', '2026-10-18', '2027')):
    sel = [T for T in withpc if lo <= T['at'] < hi]
    print('   ', label, 'launches with part_complete', len(sel), 'with milestone', sum(1 for T in sel if T['ms']))

# 2. counterfactual readings
rows = []
for T in withpc:
    est = T['estimate']
    if not est:
        continue
    cum = 0.0
    n = len(T['pc'])
    seen = set()
    for i, pc in enumerate(T['pc']):
        if pc['part'] in seen or not pc['tokens'] or pc['share'] is None:
            continue
        seen.add(pc['part'])
        cum += pc['share']
        actual = pc['tokens'] / est
        station = cum / actual
        sd_earned = sum(x['share'] for j, x in enumerate(T['pc']) if x['tokens'] and x['share'] is not None and x['tokens'] <= pc['tokens'] * 1.01 and x['part'] not in [y['part'] for y in T['pc'][:j]])
        status = sd_earned / actual
        pos = 'only' if n == 1 else ('first' if i == 0 else ('last' if i == n - 1 else 'middle'))
        rows.append({'repo': T['repo'], 'src': T['src'], 'part': pc['part'], 'pos': pos, 'n': n, 'est': est, 'tokens': pc['tokens'], 'share': pc['share'],
                     'station': round(station, 4), 'status': round(status, 4), 'read': any(m['part'] == pc['part'] for m in T['ms']),
                     'huddled': pc['part'] in T['hud'], 'outcome': (T['fin'] or {}).get('outcome'), 'at': pc['at'],
                     'batched': sum(1 for x in T['pc'] if x['tokens'] and abs(x['tokens'] - pc['tokens']) <= 0.01 * pc['tokens'])})
print('2. Part readings that could be computed:', len(rows), 'in', len({(r['repo'], r['src'], r['at'][:10]) for r in rows}), 'launches')
for pos in ('only', 'first', 'middle', 'last'):
    v = [r for r in rows if r['pos'] == pos]
    b = [r for r in v if r['station'] < 0.8]
    s = [r for r in v if r['status'] < 0.8]
    print('   ', pos, 'n', len(v), 'median cpi', round(statistics.median([r['station'] for r in v]), 3), '| below 0.8 by the station rule', len(b), 'of which read', sum(1 for r in b if r['read']), '| below 0.8 by the status-date rule', len(s))
below = [r for r in rows if r['station'] < 0.8]
tasks_below = {(r['repo'], r['src']) for r in below}
print('    launches-with-task below 0.8 at some Part by the station rule:', len(tasks_below), '| readings below:', len(below), '| of them a milestone was written for', sum(1 for r in below if r['read']), '| huddled', sum(1 for r in below if r['huddled']))
bs = [r for r in rows if r['status'] < 0.8]
print('    by the status-date rule: readings below', len(bs), 'tasks', len({(r['repo'], r['src']) for r in bs}))
# what became of the tasks below
out = {}
for r in below:
    out[r['outcome']] = out.get(r['outcome'], 0) + 1
print('    outcomes of the launches behind the below-0.8 readings (station rule):', out)
allout = {}
for T in withpc:
    o = (T['fin'] or {}).get('outcome')
    allout[o] = allout.get(o, 0) + 1
print('    outcomes of all launches with a part_complete:', allout)
# first Part: planned tokens for the Part against tokens at the reading
first = [r for r in rows if r['pos'] == 'first']
small = [r for r in first if r['share'] * r['est'] < 150000]
print('    first Parts whose planned tokens (share x estimate) are under 150,000:', len(small), 'below 0.8:', sum(1 for r in small if r['station'] < 0.8),
      '| 150,000 or more:', len(first) - len(small), 'below 0.8:', sum(1 for r in first if r['share'] * r['est'] >= 150000 and r['station'] < 0.8))
print('    tokens at the first part_complete of a launch (any position first/only): median', round(statistics.median([r['tokens'] for r in rows if r['pos'] in ('first', 'only')])), 'min', min(r['tokens'] for r in rows if r['pos'] in ('first', 'only')))
bat = [r for r in first if r['batched'] >= 2]
print('    first Parts written with another Part at the same token reading:', len(bat), 'of', len(first), '| below 0.8 among them', sum(1 for r in bat if r['station'] < 0.8), '| below 0.8 among the rest', sum(1 for r in first if r['batched'] < 2 and r['station'] < 0.8))
only = [r for r in rows if r['pos'] == 'only']
print('    only-Part readings below 0.8 (tokens over 1.25 x estimate):', [(r['repo'], r['src'][9:50], r['est'], r['tokens'], r['station'], r['outcome'], 'read' if r['read'] else 'unread') for r in only if r['station'] < 0.8])
json.dump(rows, open('/tmp/diag003/counterfactual_rows.json', 'w'), indent=0)
if '--list' in sys.argv:
    for r in sorted(below, key=lambda r: r['at']):
        print('   ', r['at'][:16], r['repo'], r['src'][9:58], r['part'], r['pos'], 'est', r['est'], 'tok', r['tokens'], 'cpi', r['station'], 'status-date', r['status'], 'READ' if r['read'] else '', r['outcome'])
