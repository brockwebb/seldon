import xml.etree.ElementTree as ET, collections, statistics as st
t=ET.parse('/Users/brock/.cache/squiddy/sq141/full_plain/junit.xml')
cases=[]
for tc in t.iter('testcase'):
    cases.append((tc.get('classname'),tc.get('name'),float(tc.get('time') or 0)))
tot=sum(c[2] for c in cases); print('n',len(cases),'total',round(tot,1))
secs=sorted([c[2] for c in cases])
for q in [0.5,0.75,0.9,0.95,0.99]:
    print('p',q,secs[int(q*len(secs))-1])
pa=[c for c in cases if 'pa001' in c[0]]; print('pa001',sum(c[2] for c in pa))
rest=[c for c in cases if 'pa001' not in c[0]]; rt=sum(c[2] for c in rest)
print('excluding pa001 total',round(rt,1),'per test',round(rt/len(rest),3))
# bins
bins=[(0,0.1),(0.1,0.5),(0.5,1),(1,2),(2,5),(5,10),(10,60),(60,1e9)]
for a,b in bins:
    sel=[c[2] for c in rest if a<=c[2]<b]
    print(f'{a}-{b}: n={len(sel)} sec={sum(sel):.1f} share={sum(sel)/rt:.3f}')
byf=collections.defaultdict(lambda:[0,0.0])
for c in rest: byf[c[0].rsplit('.',0)[0]][0]+=1
print('--- >=10s')
for c in sorted(rest,key=lambda c:-c[2]):
    if c[2]<10: break
    print(f'{c[2]:.1f} {c[0]}::{c[1]}')
print('--- by file (excluding pa001), files with >=40s')
agg=collections.defaultdict(lambda:[0,0.0,0])
for c in rest:
    a=agg[c[0]]; a[0]+=1; a[1]+=c[2]; a[2]+= c[2]>=2
for f,(n,s,h) in sorted(agg.items(),key=lambda kv:-kv[1][1])[:30]:
    print(f'{f} n={n} s={s:.1f} share={s/rt:.3f} ge2s={h}')
