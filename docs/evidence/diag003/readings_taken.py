"""Read-only: every milestone in every store beside its task's other milestones, launch estimate and finish.
Prints the is / is not counts. With --md writes the evidence tables to the path given."""
import json, sys, statistics
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from stores import load, REPOS

def ts(e):
    return (e.get('timestamp') or '')[:19]

rows = []        # one per milestone
tasks = {}       # (repo, tid) -> dict
counts = {}
for repo in REPOS:
    evs, bad, path = load(repo)
    launched, pcs = {}, {}
    for e in evs:
        p = e.get('payload') or {}
        t = e.get('event_type')
        tid = p.get('task_id')
        if t == 'dispatch_launched':
            launched.setdefault(tid, []).append(e)
            tasks.setdefault((repo, tid), {'src': p.get('source_file'), 'ms': [], 'pc': [], 'fin': [], 'hud': [], 'closed': [], 'stops': [], 'launches': 0})
            tasks[(repo, tid)]['launches'] += 1
            tasks[(repo, tid)]['src'] = p.get('source_file')
        elif (repo, tid) in tasks:
            T = tasks[(repo, tid)]
            if t == 'part_complete':
                T['pc'].append((ts(e), p.get('part'), p.get('tokens'), p.get('planned_share'), e['_line']))
            elif t == 'milestone':
                T['ms'].append({'at': ts(e), 'line': e['_line'], **{k: p.get(k) for k in ('part', 'tokens', 'estimate', 'earned', 'actual', 'cpi', 'planned_share', 'defect', 'parts_defaulted')}})
            elif t == 'huddle':
                T['hud'].append((ts(e), p.get('opened_by'), p.get('part'), p.get('huddle_id'), e['_line']))
            elif t == 'huddle_closed':
                T['closed'].append((ts(e), p.get('huddle_id'), p.get('cause'), p.get('gate'), e.get('actor'), e['_line']))
            elif t == 'dispatch_finished':
                T['fin'].append((ts(e), p.get('outcome'), e['_line']))
            elif t == 'session_stop':
                T['stops'].append((ts(e), p.get('kind'), p.get('reason'), e['_line']))
    n_l = len([k for k in tasks if k[0] == repo])
    since = [k for k in tasks if k[0] == repo]
    counts[repo] = {'launched_tasks': n_l,
                    'with_part_complete': sum(1 for k in since if tasks[k]['pc']),
                    'with_milestone': sum(1 for k in since if tasks[k]['ms']),
                    'milestones': sum(len(tasks[k]['ms']) for k in since),
                    'cpi_huddles': sum(1 for k in since for h in tasks[k]['hud'] if h[1] == 'cpi')}

print(json.dumps(counts, indent=1))
tot = {k: sum(c[k] for c in counts.values()) for k in next(iter(counts.values()))}
print('TOTAL', tot)

# per milestone rows: position within the task's declared order of completion
first, later, single = [], [], []
below_no_huddle = []
for (repo, tid), T in tasks.items():
    ms = T['ms']
    if not ms:
        continue
    # group by launch is not kept; position by order of milestone events for the task
    hud_parts = {(h[2]) for h in T['hud'] if h[1] == 'cpi'}
    for i, m in enumerate(ms):
        m['repo'], m['tid'], m['src'] = repo, tid, T['src']
        m['pos'] = i
        m['n'] = len(ms)
        m['huddled'] = m['part'] in hud_parts and m['cpi'] is not None and m['cpi'] < 0.8
        m['fin'] = T['fin'][-1][1] if T['fin'] else None
        # how many part_complete records carry a token count within 1% of this one's (written together)
        toks = [pc[2] for pc in T['pc'] if pc[2]]
        m['same_reading'] = sum(1 for x in toks if m['tokens'] and abs(x - m['tokens']) <= 0.01 * m['tokens'])
        m['last_cpi'] = ms[-1]['cpi']
        m['final_actual'] = max((x['actual'] or 0) for x in ms)
        rows.append(m)
        if m['cpi'] is not None and m['cpi'] < 0.8 and not m['huddled']:
            below_no_huddle.append(m)

def cls(m):
    if m['n'] == 1:
        return 'only Part'
    return 'first Part' if m['pos'] == 0 else ('last Part' if m['pos'] == m['n'] - 1 else 'middle Part')

table = {}
for m in rows:
    if m['cpi'] is None:
        k = (cls(m), 'no cpi')
    else:
        k = (cls(m), 'below 0.8' if m['cpi'] < 0.8 else '0.8 or above')
    table[k] = table.get(k, 0) + 1
print('milestones by position and reading:')
for k in sorted(table):
    print('  ', k, table[k])
print('below 0.8 with no huddle recorded:', [(m['repo'], m['src'], m['part'], m['cpi'], m['at']) for m in below_no_huddle])

for name in ('only Part', 'first Part', 'middle Part', 'last Part'):
    v = [m['cpi'] for m in rows if cls(m) == name and m['cpi'] is not None]
    if v:
        print(name, 'n', len(v), 'median', round(statistics.median(v), 3), 'min', min(v), 'max', max(v))

# first-Part planned tokens (share x estimate) against the reading
print('first Parts (multi-Part tasks): planned tokens for the Part, tokens at its reading, cpi, final cpi, final actual share')
for m in sorted([m for m in rows if cls(m) == 'first Part'], key=lambda m: (m['cpi'] is None, m['cpi'])):
    pl = (m['planned_share'] or 0) * (m['estimate'] or 0)
    print('  ', m['repo'], (m['src'] or '')[9:60], m['part'], 'planned', int(pl), 'tokens', m['tokens'], 'cpi', m['cpi'], 'same_reading', m['same_reading'], 'last', m['last_cpi'], 'final_actual', m['final_actual'], m['fin'], 'H' if m['huddled'] else '')
print('only Parts:')
for m in sorted([m for m in rows if cls(m) == 'only Part'], key=lambda m: (m['cpi'] is None, m['cpi'])):
    print('  ', m['repo'], (m['src'] or '')[9:60], 'est', m['estimate'], 'tokens', m['tokens'], 'cpi', m['cpi'], m['fin'], 'H' if m['huddled'] else '')
print('huddles and closures:')
for (repo, tid), T in tasks.items():
    for h in T['hud']:
        cl = [c for c in T['closed'] if c[1] == h[3]]
        print('  ', repo, (T['src'] or '')[9:50], h[0], h[1], h[2], 'CLOSED ' + str(cl[0][0]) + ' by ' + str(cl[0][4]) if cl else 'open', '| finish:', T['fin'][-1][1] if T['fin'] else None, '| stops:', [(s[1], s[2]) for s in T['stops']])
json.dump({'rows': rows, 'counts': counts}, open('/tmp/diag003/rows.json', 'w'), indent=1, default=str)
