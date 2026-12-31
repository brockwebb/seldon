#!/usr/bin/env python3
"""SEL-392 Part B: the built rule (`stations.changed_nothing`) over the recorded rounds, beside today's.

    PYTHONPATH=$(pwd -P) python docs/evidence/a_round_that_changed_nothing/tools/replay_rule.py

Read only. Each round's `rows_fingerprint` is made from its record and its commit is taken from its `gate_run`. Prints
the sessions the two rules let go at different rounds."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import replay as R
from seldon.core import stations as S
from seldon.core.events import store_path
vol=S.STATIONS_DEFAULTS["no_progress_volatile"]
def did(p,runs):
    r=runs.get((p.get('gate')or{}).get('gate_run'))or{}
    return {"commit":None if r.get('dirty') else r.get('commit'),"dirt":p.get('dirt'),"rows_fingerprint":S.rows_fingerprint(R.gate_parts(p),p.get('gate'),vol,200)}
for d in sorted(Path('/Users/brock/GitHub').iterdir()):
    if not (d/'seldon.yaml').is_file(): continue
    st=Path(store_path(d))
    if not st.is_file(): continue
    evs=R.load(st,'2026-12-31T04:00:00Z'); runs={e['event_id']:e['payload'] for e in evs if e['event_type']=='gate_run'}
    src={e['payload'].get('child_session_id'):(e['payload'].get('source_file')or'')[20:45] for e in evs if e['event_type']=='dispatch_launched'}
    ses={}
    for e in evs:
        if e['event_type']=='stop_gate': ses.setdefault(e['payload'].get('child_session_id'),[]).append(e['payload'])
    for sid,ps in ses.items():
        def first(rule):
            for k in range(1,len(ps)):
                a,b=ps[k-1],ps[k]
                if a['verdict']=='block' and b['verdict'] in('block','no_progress') and rule(a,b): return k+1
        out=lambda a,b:S.round_fingerprint(R.gate_parts(a),vol)==S.round_fingerprint(R.gate_parts(b),vol)
        o=first(out); n=first(lambda a,b:out(a,b) or S.changed_nothing(did(a,runs),did(b,runs)))
        if n and n!=o: print(d.name,src.get(sid),sid[:8],'today',o,'new',n,'of',len(ps),ps[-1]['verdict'])
