import xml.etree.ElementTree as ET, sys, collections
J='/Users/brock/GitHub/critical-thinking-ai/logs/dispatch/2026-12-06_CTAI-089_the_merge_gate_runs_what_a_change_touched_by_declared_slices_as_factory_fac312_did_and_the_whole_suite_runs_on_main_on_a_schedule.gate.20261206T170302Z-83a5058b.p41332.junit.xml'
t=ET.parse(J)
want=sys.argv[1:]
by=collections.defaultdict(list)
for tc in t.iter('testcase'):
    cn=tc.get('classname',''); f='tests/'+cn.split('.')[-1]+'.py' if cn.startswith('tests.') else cn
    st='skip' if tc.find('skipped') is not None else ('fail' if tc.find('failure') is not None or tc.find('error') is not None else 'ok')
    by[f].append((tc.get('name'),float(tc.get('time',0)),st))
for w in want:
    rows=by.get(w,[])
    print('##',w,len(rows),round(sum(r[1] for r in rows),2))
    for r in rows: print(f'  {r[1]:7.2f} {r[2]} {r[0]}')
if not want:
    print(list(by)[:5])
