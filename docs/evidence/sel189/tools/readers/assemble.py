import csv, json, os, sys
sys.path.insert(0, '/tmp/sel189')
from top20 import TOP20
W='/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/'
B='/Users/brock/GitHub/critical-thinking-ai/'
d=json.load(open(W+'docs/evidence/sel189/data/critical-thinking-ai_junit_profile.json'))
sec={r['file']:r['seconds'] for r in d['files_ranked']}
rows={}
for f,checks,cls,sl,reason in TOP20:
    rows[f]=dict(checks=checks,**{'class':cls},should_live=sl,reason=reason)
for i in range(4):
    for r in csv.DictReader(open(f'/tmp/sel189/part{i}.csv')):
        f=r['file'].strip()
        assert f not in rows, f
        rows[f]={k:(r.get(k) or '').strip() for k in ('checks','class','should_live','reason')}
files=sorted('tests/'+x for x in os.listdir(B+'tests') if not x.startswith('__'))
missing=[f for f in files if f not in rows]; extra=[f for f in rows if f not in files]
print('missing',missing,'extra',extra)
classes={'machinery','inspection','product','residue'}
bad=[(f,r['class']) for f,r in rows.items() if r['class'] not in classes]
print('bad class',bad)
out=W+'docs/evidence/sel189/work/ctai_tests_ownership.csv'
os.makedirs(os.path.dirname(out),exist_ok=True)
tot={}
with open(out,'w',newline='',encoding='utf-8') as fh:
    w=csv.writer(fh)
    w.writerow(['file','lines','test_seconds','checks','class','should_live','reason'])
    for f in sorted(files,key=lambda f:(-(sec.get(f) or 0),f)):
        r=rows[f]
        n=sum(1 for _ in open(B+f,errors='replace'))
        s=sec.get(f)
        w.writerow([f,n,'' if s is None else s,r['checks'],r['class'],r['should_live'],r['reason']])
        t=tot.setdefault(r['class'],[0,0,0.0,0]); t[0]+=1; t[1]+=n; t[2]+=s or 0; t[3]+= 1 if f.endswith('.py') and s is not None else 0
for k,v in sorted(tot.items()): print(k,'files',v[0],'test files',v[3],'lines',v[1],'seconds',round(v[2],2))
print('total',sum(v[0] for v in tot.values()),sum(v[1] for v in tot.values()),round(sum(v[2] for v in tot.values()),2))
