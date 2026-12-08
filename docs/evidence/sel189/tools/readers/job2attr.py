"""SEL-189 Job 2: attribute each top-20 test over 1 s to the heavy fixture that dominates it (by reading its source)."""
import xml.etree.ElementTree as ET, collections, json
J='/Users/brock/GitHub/critical-thinking-ai/logs/dispatch/2026-12-06_CTAI-089_the_merge_gate_runs_what_a_change_touched_by_declared_slices_as_factory_fac312_did_and_the_whole_suite_runs_on_main_on_a_schedule.gate.20261206T170302Z-83a5058b.p41332.junit.xml'
W='/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/'
d=json.load(open(W+'docs/evidence/sel189/data/critical-thinking-ai_junit_profile.json'))
top=[r['file'] for r in d['files_ranked'][:20]]
by=collections.defaultdict(list)
for tc in ET.parse(J).iter('testcase'):
    f='tests/'+tc.get('classname','').split('.')[-1]+'.py'
    by[f].append((tc.get('name'),float(tc.get('time',0))))
G,K,M,L,T,P,R='generator check child','SIGKILL resume harness','real manifest parse','in-process ledger replay','real graph tree hash','primary served export','real tracked records'
A={
 ('tests/test_ctai014.py','test_a_killed_judge'):K,
 ('tests/test_ctai066.py','test_earlier_records'):G, ('tests/test_ctai066.py','test_every_generated'):G,
 ('tests/test_review010f1.py','test_every_regenerated'):G,
 ('tests/test_ctai065.py','test_chapter_1s_record'):G, ('tests/test_ctai065.py','test_every_generated'):G,
 ('tests/test_review009f1.py','test_f01_every_finished'):G,
 ('tests/test_review009f2.py','test_f04_ctai015s_rater'):L, ('tests/test_review009f2.py','test_f04_ctai057s_screen'):L,
 ('tests/test_review009f2.py','test_f05_the_basis'):R,
 ('tests/test_ctai029.py','test_selection_skips'):M, ('tests/test_ctai029.py','test_search_sigkill'):K,
 ('tests/test_ctai057.py','test_every_generated'):G, ('tests/test_ctai057.py','test_chapter_1s_record'):G,
 ('tests/test_review003f1_ctai009.py','test_f04_the_retraction'):M, ('tests/test_review003f1_ctai009.py','test_f04_the_quality_page'):M,
 ('tests/test_review003f1_ctai009.py','test_f13_an_empty_weak'):M, ('tests/test_review003f1_ctai009.py','test_f06_the_quality_page'):M,
 ('tests/test_review003f1_ctai009.py','test_f06_a_ceiling'):M,
 ('tests/test_ctai030.py','test_a_killed_pilot'):K,
 ('tests/test_ctai034.py','test_a_killed_pilot'):K,
 ('tests/test_ctai047.py','test_a_killed_run'):K, ('tests/test_ctai047.py','test_the_catalogue'):G, ('tests/test_ctai047.py','test_a_copy_held'):K,
 ('tests/test_review002f1_scope_search_seeds_and_entries.py','test_f01_the_licence_list'):R,
 ('tests/test_review002f1_scope_search_seeds_and_entries.py','test_f01_every_held_text'):M,
 ('tests/test_review002f1_scope_search_seeds_and_entries.py','test_f04_a_journal'):R,
 ('tests/test_review002f1_scope_search_seeds_and_entries.py','test_f03_the_jasa'):M,
 ('tests/test_review002f1_scope_search_seeds_and_entries.py','test_f11_a_found'):M,
 ('tests/test_review002f1_scope_search_seeds_and_entries.py','test_f02_the_live_seeds'):R,
 ('tests/test_review002f1r_jasa_item_retired_and_released.py','test_no_declared'):M,
 ('tests/test_review002f1r_jasa_item_retired_and_released.py','test_the_two_editions'):M,
 ('tests/test_review002f1r_jasa_item_retired_and_released.py','test_the_arxiv'):M,
 ('tests/test_review002f1r_jasa_item_retired_and_released.py','test_the_jasa'):M,
 ('tests/test_review002f1r_jasa_item_retired_and_released.py','test_the_served_release'):P,
 ('tests/test_ctai067.py','test_cheng'):M, ('tests/test_ctai067.py','test_the_generated'):G, ('tests/test_ctai067.py','test_the_routes_loop'):K,
 ('tests/test_ctai067.py','test_elephant'):M,
 ('tests/test_ctai062.py','test_the_routes_loop'):K, ('tests/test_ctai062.py','test_the_search_loop'):K, ('tests/test_ctai062.py','test_the_generated'):G,
 ('tests/test_ctai062.py','test_a_reopen'):M, ('tests/test_ctai062.py','test_the_fermi'):M,
 ('tests/test_ctai022.py','test_probe'):T,
 ('tests/test_ctai052.py','test_loop_'):K, ('tests/test_ctai052.py','test_the_generated'):G,
 ('tests/test_ctai072.py','test_'):M,
 ('tests/test_ctai009.py','test_the_data_dictionary'):G, ('tests/test_ctai009.py','test_a_killed_fetch'):K,
}
agg=collections.defaultdict(lambda:[0,0.0,set()]); other=0.0; total=0.0; unattr=[]
for f in top:
    for n,t in by[f]:
        total+=t
        k=next((v for (ff,p),v in A.items() if ff==f and n.startswith(p)),None)
        if k is None or t<1.0:
            other+=t
            if t>=1.0: unattr.append((f,n,t))
            continue
        agg[k][0]+=1; agg[k][1]+=t; agg[k][2].add(f)
print('| dominant fixture | tests | files | seconds | share of top-20 seconds |\n|---|---:|---:|---:|---:|')
for k,(n,s,fs) in sorted(agg.items(),key=lambda x:-x[1][1]):
    print(f'| {k} | {n} | {len(fs)} | {s:.1f} | {100*s/total:.1f} % |')
print(f'| tests under 1 s, or not attributed | | | {other:.1f} | {100*other/total:.1f} % |')
print(f'| **top-20 total** | | 20 | {total:.1f} | 100 % |')
print('unattributed >=1s:',unattr)
