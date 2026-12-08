import json,sys,statistics as st
rows=[]
for i,l in enumerate(open('/Users/brock/GitHub/squiddy/kit/ledger/passes.jsonl'),1):
    l=l.strip()
    if not l: continue
    e=json.loads(l); p=e.get('payload',{})
    runs=p.get('runs',[])
    for r in runs:
        n=r.get('passed',0)+r.get('skipped',0)+r.get('xfailed',0)+r.get('failed',0)+r.get('errors',0)
        rows.append((i,e['ts'][:16],p.get('commit','')[:8],len(runs),r.get('passed'),n,r.get('deselected'),r.get('seconds'),r.get('failed'),p.get('passed'),p.get('pytest_args')))
# per pass summary
from collections import OrderedDict
byline=OrderedDict()
for r in rows: byline.setdefault(r[0],[]).append(r)
print("line|ts|commit|nruns|passed|collected|desel|sec_median|sec_min|sec_max|s_per_test|pass_ok|args")
for k,v in byline.items():
    secs=[x[7] for x in v]; m=st.median(secs)
    print(f"{k}|{v[0][1]}|{v[0][2]}|{v[0][3]}|{v[0][4]}|{v[0][5]}|{v[0][6]}|{m}|{min(secs)}|{max(secs)}|{m/v[0][5]:.3f}|{v[0][9]}|{' '.join(v[0][10] or [])}")
