import json,statistics as st
for n,f in {'seldon':'/Users/brock/GitHub/seldon/.git/seldon/events.jsonl','factory':'/Users/brock/GitHub/factory/.git/seldon/events.jsonl','ctai':'/Users/brock/GitHub/critical-thinking-ai/seldon_events.jsonl'}.items():
    r=[]
    for l in open(f):
        if '"gate_run"' in l:
            e=json.loads(l);q=e.get('payload') or {}
            if e['event_type']=='gate_run' and q.get('tier')=='full' and q.get('outcome')!='timeout' and e['timestamp']>'2026-12-12' and q.get('load1_start') is not None and q['seconds']>100: r.append(((q['load1_start']+q['load1_end'])/2,q['seconds']))
    for a,b in((0,12),(12,25),(25,40),(40,999)):
        x=[s for l,s in r if a<=l<b]
        if x: print(n,a,b,len(x),'median',round(st.median(x)),'max',round(max(x)))
