import json, xml.etree.ElementTree as ET, collections
J='/Users/brock/GitHub/factory/logs/dispatch/2026-12-06_FAC-321_factorys_event_store_leaves_the_working_tree_by_the_cut_over_seldon_built.gate.20261206T174423Z-b2a54875.p422.junit.xml'
t=ET.parse(J); r=t.getroot()
print(r.tag, r.attrib)
for s in r.iter('testsuite'):
    print('suite', s.attrib)
    for p in s.iter('property'): print(' prop', p.attrib)
p=json.load(open('/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/docs/evidence/sel189/data/factory_junit_profile.json'))
top=[f['file'] for f in p['files_ranked'][:20]]
by=collections.defaultdict(list)
for c in r.iter('testcase'):
    cn=c.get('classname'); f='tests/'+cn.split('.')[1]+'.py' if cn.startswith('tests.') else cn
    by[f].append((float(c.get('time',0)),c.get('name')))
json.dump({k:v for k,v in by.items()},open('/tmp/sel189/per_test.json','w'))
for f in top:
    L=sorted(by[f],reverse=True)
    print('\n==',f,len(L),round(sum(x for x,_ in L),2))
    for x,n in L: print('  %.2f %s'%(x,n))
