"""Read-only. Of the first-of-several Part readings below 0.8 by the station's rule, how many sit on a task whose
last recorded Part reads 0.8 or above by the same rule (keyed by task file and estimate, so a relaunch is read with
its task); and the state walk of the two tasks whose finish carries no outcome. Reads
/tmp/diag003/counterfactual_rows.json, which readings_recomputed.py writes."""
import json, sys, collections
rows = json.load(open('/tmp/diag003/counterfactual_rows.json'))
# final reading per launch, keyed by (repo, src, date of first record is not unique) -> group consecutive rows by launch
launch = collections.defaultdict(list)
for r in rows:
    launch[(r['repo'], r['src'], r['est'])].append(r)
low_first = [r for r in rows if r['pos'] == 'first' and r['station'] < 0.8]
ok = 0
for r in low_first:
    g = [x for x in launch[(r['repo'], r['src'], r['est'])] if x['at'] >= r['at']]
    # the launch's last record after this one (same launch: n equal)
    g = [x for x in g if x['n'] == r['n']]
    final = max(g, key=lambda x: x['at'])
    if final['station'] >= 0.8:
        ok += 1
print('low first Parts:', len(low_first), 'whose launch\'s last recorded Part reads 0.8 or above by the station rule:', ok)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from stores import load
evs, _, _ = load('seldon')
for tid in ('defca7cc-25c8-4665-b493-97dd413f513f', '3bb19003-3d22-4d33-9e92-754e8144fb17'):
    st = [(e.get('timestamp', '')[:19], (e.get('payload') or {}).get('from_state'), (e.get('payload') or {}).get('to_state')) for e in evs
          if e.get('event_type') == 'artifact_state_changed' and (e.get('payload') or {}).get('artifact_id') == tid]
    print(tid[:8], st)
