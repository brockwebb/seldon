import xml.etree.ElementTree as ET, sys, collections, json, re
base='/Users/brock/GitHub/hazbrief-mcp/logs/dispatch/scheduled.gate.20261204T061627Z-dfc78e23.'
rows=[]
for p in ['p45225','p59269']:
    t=ET.parse(base+p+'.junit.xml')
    for tc in t.iter('testcase'):
        cn=tc.get('classname') or ''
        parts=cn.split('.')
        f='tests/'+parts[1]+'.py' if cn.startswith('tests.') and len(parts)>1 else cn
        rows.append((f,tc.get('name'),float(tc.get('time') or 0),p))
json.dump(rows,open('/tmp/sel189/hb_rows.json','w'))
files=sys.argv[1:]
for f in files:
    rs=[r for r in rows if r[0]==f]
    rs.sort(key=lambda r:-r[2])
    tot=sum(r[2] for r in rs)
    print(f"== {f} n={len(rs)} tot={tot:.1f} tiers={dict(collections.Counter(r[3] for r in rs))}")
    g=collections.defaultdict(list)
    for r in rs: g[re.sub(r'\[.*','',r[1])].append(r[2])
    for k,v in sorted(g.items(), key=lambda kv:-sum(kv[1]))[:14]:
        print(f"  {k:62s} n={len(v):3d} sum={sum(v):7.1f} max={max(v):6.1f} med={sorted(v)[len(v)//2]:6.2f}")
    print("  top5:",[(r[1][:60],round(r[2],1)) for r in rs[:5]])
    print("  n>1s:",sum(1 for r in rs if r[2]>1),"sec in >1s:",round(sum(r[2] for r in rs if r[2]>1),1), "n<0.1s:",sum(1 for r in rs if r[2]<0.1))
