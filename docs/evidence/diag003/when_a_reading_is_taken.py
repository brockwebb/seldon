"""Read-only. Is a milestone written only when the session outlives its first Stop-gate record by a poll?
Session end = launch time + the finish's wall_clock_s (the session's run, as `_run` times it)."""
import json, sys, statistics
from datetime import datetime, timedelta
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from stores import load, REPOS

def dt(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))

L = []
for repo in REPOS:
    evs, bad, path = load(repo)
    cur = {}
    for e in evs:
        p = e.get('payload') or {}
        t = e.get('event_type')
        tid = p.get('task_id')
        if t == 'dispatch_launched':
            cur[tid] = {'repo': repo, 'src': p.get('source_file'), 'at': e.get('timestamp'), 'pc': 0, 'ms': [], 'sg': [], 'fin': None, 'wall': None,
                        'launched_at': p.get('launched_at')}
            L.append(cur[tid])
        elif tid in cur:
            T = cur[tid]
            if t == 'part_complete':
                T['pc'] += 1
            elif t == 'milestone':
                T['ms'].append(e.get('timestamp'))
            elif t == 'stop_gate':
                T['sg'].append((e.get('timestamp'), p.get('verdict')))
            elif t == 'dispatch_finished' and T['fin'] is None:
                T['fin'] = e.get('timestamp')
                T['wall'] = p.get('wall_clock_s')

sel = [T for T in L if T['pc'] and T['at'] >= '2026-10-18' and T['sg'] and T['wall'] is not None]
print('launches since 2026-10-18 with a part_complete, a stop_gate record and a timed session:', len(sel))
rows = []
for T in sel:
    end = dt(T['at']) + timedelta(seconds=float(T['wall']))
    first = dt(T['sg'][0][0])
    lived = (end - first).total_seconds()
    ms_before_end = [m for m in T['ms'] if dt(m) <= end + timedelta(seconds=5)]
    rows.append((lived, bool(T['ms']), bool(ms_before_end), T))
for lo, hi in ((-1e9, 60), (60, 300), (300, 600), (600, 1e9)):
    g = [r for r in rows if lo <= r[0] < hi]
    print(f'  session ended {lo if lo > -1e8 else "under"}..{hi if hi < 1e8 else "over"} s after its first stop_gate record: n {len(g)}, milestone written {sum(1 for r in g if r[1])}, of them while the session ran {sum(1 for r in g if r[2])}')
# the milestone launches whose session ended < 300 s after the first stop gate: when was the milestone written relative to finish?
odd = [r for r in rows if r[0] < 300 and r[1]]
print('  milestones for sessions that ended inside one poll:', len(odd))
for lived, _, inrun, T in odd[:40]:
    ms = dt(T['ms'][0]); fin = dt(T['fin']) if T['fin'] else None
    end = dt(T['at']) + timedelta(seconds=float(T['wall']))
    print('     ', T['repo'], T['src'][9:50], 'lived', round(lived), 's; milestone', round((ms - end).total_seconds()), 's after session end;', round((ms - fin).total_seconds()) if fin else None, 's after finish record')
