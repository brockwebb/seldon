import json,os
W='/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/'
B='/Users/brock/GitHub/critical-thinking-ai/'
d=json.load(open(W+'docs/evidence/sel189/data/critical-thinking-ai_junit_profile.json'))
sec={r['file']:r for r in d['files_ranked']}
files=sorted(os.listdir(B+'tests'))
rows=[]
for f in files:
    p='tests/'+f
    n=sum(1 for _ in open(B+p,errors='replace'))
    r=sec.get(p)
    rows.append((p,n,r['seconds'] if r else None,r['tests'] if r else None))
rows.sort(key=lambda x:-(x[2] or 0))
for i,r in enumerate(rows): print(i+1,*r)
print('missing from tree:',[k for k in sec if k not in ['tests/'+f for f in files]])
