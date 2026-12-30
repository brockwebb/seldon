import json,glob,os,time,collections,re
cut=time.time()-14*86400
sk=collections.defaultdict(lambda:collections.defaultdict(set)); mc=collections.defaultdict(lambda:collections.defaultdict(set)); ag=collections.defaultdict(lambda:collections.defaultdict(set)); n=collections.Counter(); tools=collections.defaultdict(set)
for f in glob.glob('/Users/brock/GitHub/*/logs/dispatch/*.log'):
    if os.path.getmtime(f)<cut or f.endswith('.supervisor.log'): continue
    repo=f.split('/')[4]; sid=None; seen=False
    for l in open(f,errors='replace'):
        if '"subtype":"init"' in l and not seen: seen=True; n[repo]+=1
        if '"tool_use"' not in l: continue
        try: d=json.loads(l)
        except Exception: continue
        m=d.get('message') or {}
        for c in (m.get('content') or []) if isinstance(m,dict) else []:
            if isinstance(c,dict) and c.get('type')=='tool_use':
                t=c.get('name',''); i=c.get('input') or {}
                if t=='Skill': sk[repo][i.get('skill')].add(f)
                elif t.startswith('mcp__'): mc[repo][t].add(f)
                elif t in('Agent','Task'): ag[repo][i.get('subagent_type')].add(f)
                elif t=='LSP': ag[repo]['LSP-tool'].add(f)
print(n)
for nm,D in(('skill',sk),('mcp',mc),('agent',ag)):
    tot=collections.Counter()
    for r in D:
        for k,v in D[r].items(): tot[k]+=len(v)
    print(nm,'ALL',tot.most_common()); print(nm,'seldon',{k:len(v) for k,v in D['seldon'].items()})
