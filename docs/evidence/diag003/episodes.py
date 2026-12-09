"""Read-only: the whole record of each task that holds a cpi huddle, in store order (stations and dispatch events
only), with the fields that decide the CPI reading."""
import json, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from stores import load, REPOS

KEEP = {'dispatch_launched', 'part_complete', 'milestone', 'huddle', 'huddle_closed', 'stop_gate',
        'dispatch_finished', 'session_stop', 'spend_estimate_passed', 'andon_halted', 'andon_reaped',
        'dispatch_redriven', 'dispatch_regated', 'dispatch_merged', 'task_state_changed', 'first_article',
        'first_article_pass', 'boundary', 'dispatch_refused'}

def brief(e):
    p = e.get('payload') or {}
    t = e.get('event_type')
    f = {}
    if t == 'dispatch_launched':
        for k in ('source_file', 'estimate', 'spend', 'ceiling', 'spend_ceiling', 'model', 'worktree', 'floor', 'budget', 'band'):
            if k in p: f[k] = p[k]
        f['keys'] = sorted(p.keys())
    elif t == 'part_complete':
        f = {k: p.get(k) for k in ('part', 'tokens', 'planned_share', 'cwd', 'branch') if k in p}
    elif t == 'milestone':
        f = {k: p.get(k) for k in ('part', 'tokens', 'estimate', 'earned', 'actual', 'cpi', 'defect', 'planned_share', 'parts_defaulted')}
        f['checks'] = [(c.get('outcome'), round(c.get('seconds') or 0, 1)) for c in p.get('checks') or []]
    elif t in ('huddle', 'huddle_closed'):
        f = {k: p.get(k) for k in ('huddle_id', 'opened_by', 'reading', 'cause', 'gate', 'part')}
        f['actor'] = e.get('actor')
    elif t == 'dispatch_finished':
        f = {k: p.get(k) for k in ('outcome', 'tokens', 'exit', 'seconds', 'result_present')}
        m = p.get('merge') or {}
        f['merge'] = {k: m.get(k) for k in ('merged', 'reason') if k in m}
        f['keys'] = sorted(p.keys())
    elif t == 'stop_gate':
        f = {'verdict': p.get('verdict'), 'reason': p.get('reason'), 'why': str(p.get('why'))[:120],
             'parts': [(x.get('part'), [(c.get('outcome')) for c in x.get('checks') or []]) for x in p.get('parts') or []]}
    elif t == 'session_stop':
        f = {k: p.get(k) for k in ('station', 'kind', 'reason', 'by')}
    else:
        f = {k: (str(v)[:100]) for k, v in list(p.items())[:8] if k != 'task_id'}
    return f

TASKS = {
    'seldon': ['defca7cc-25c8-4665-b493-97dd413f513f', '3bb19003-3d22-4d33-9e92-754e8144fb17', 'b9de5e0e-e1b2-4383-85b1-dc39c3f31795'],
    'squiddy': ['a0e43099-9256-4906-8dfd-247fffbd44f4'],
    'factory': ['b5f9ef0a-f3ef-4427-8487-050dd01bd5b4', '00fdd6d2-da3f-481a-b6f5-11d287fae3c1'],
}
for repo, tids in TASKS.items():
    evs, bad, path = load(repo)
    for tid in tids:
        print('=' * 20, repo, tid)
        for e in evs:
            p = e.get('payload') or {}
            if e.get('event_type') not in KEEP:
                continue
            if p.get('task_id') != tid and p.get('artifact_id') != tid:
                continue
            print(e['_line'], (e.get('timestamp') or '')[:19], e.get('event_type'), json.dumps(brief(e))[:700])
