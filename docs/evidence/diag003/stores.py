"""Read-only extract: every `huddle` event in every registered repository's event store, and for the cpi ones the
task's launches, part_complete, milestone, huddle closures and finishes. Writes nothing but stdout."""
import json, sys, os
from pathlib import Path
import yaml

ROOT = Path('/Users/brock/GitHub')
REPOS = ['seldon', 'squiddy', 'hazbrief-mcp', 'ai-readiness-kg', 'icsp_notebook', 'arnold', 'aacps-ai-policy',
         'critical-thinking-ai', 'factory']

def store_of(repo):
    p = ROOT / repo
    for cand in (p / '.git' / 'seldon' / 'events.jsonl', p / 'seldon_events.jsonl'):
        if cand.is_file():
            return cand
    return None

def load(repo):
    path = store_of(repo)
    out, bad = [], 0
    if path is None:
        return out, bad, None
    with open(path, encoding='utf-8', errors='replace') as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                bad += 1
                continue
            e['_line'] = i
            out.append(e)
    return out, bad, path

if __name__ == '__main__':
    for repo in REPOS:
        evs, bad, path = load(repo)
        hud = [e for e in evs if e.get('event_type') == 'huddle']
        types = {}
        for e in hud:
            k = (e.get('payload') or {}).get('opened_by')
            types[k] = types.get(k, 0) + 1
        ms = [e for e in evs if e.get('event_type') == 'milestone']
        print(repo, path, 'events', len(evs), 'bad', bad, 'huddles', types, 'milestones', len(ms))
        for e in hud:
            p = e.get('payload') or {}
            if p.get('opened_by') == 'cpi':
                print('   ', e['_line'], e.get('timestamp') or e.get('ts'), json.dumps(p)[:600])
