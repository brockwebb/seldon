import re
S='/Users/brock/GitHub/critical-thinking-ai/scripts/'
want={
 'ctai007/fetch_free.py':['rows','identity','finished','unit_key'],
 'egress.py':['lifted','recorded_refusals','refusal_stands'],
 'served_release.py':['carries','home_ledger'],
 'ctai015/evidence.py':['build'],
 'ctai015/page.py':['rule_sentence','badge'],
 'ctai015/candidates.py':['keep_for'],
 'ctai062/report.py':['held_md','data'],
 'ctai029/search.py':['units','select','known_ids'],
 'ctai029/restore_untouched.py':['edits'],
 'ctai029/no_text.py':['decisions'],
 'ctai009/common.py':['require','Fetcher','get','cached','manifest','graph_state','release_row','release_mismatch'],
 'ctai009/report.py':['classify','edges_md','defects_md','md','share_sentence','topics'],
 'ctai009/quality_page.py':['build','notice_kind'],
 'ctai009/edges.py':['main','step1_2','fred_path'],
 'ctai009/sources.py':['licence_found','authority_part','checks'],
 'ctai009/defects.py':['shared_keys','item2'],
 'ctai009/dictionary.py':['undefined_rows'],
 'ctai064/spot_check.py':['main'],
 'ctai006/spot_check.py':['main'],
 'ctai014/rds.py':['read_frame'],
 'ctai014/links.py':['kappa','pilot_sample','main'],
 'ctai052/routes.py':['finished'],
 'ctai052/rows.py':['finished'],
 'ctai050/fetch.py':['unit_key'],
 'ctai065/run.py':['serves_of','check_allocation','check_promise','retitle','shown_by_serving_chapters','points15'],
 'ctai066/run.py':['check_reuse_rated','rated_elsewhere'],
 'ctai030/pilot30.py':['agreement','main','first'],
}
for f,names in want.items():
    try: L=open(S+f).read().splitlines()
    except FileNotFoundError: print(f,'MISSING'); continue
    defs=[(i+1,re.match(r'\s*(?:def|class)\s+(\w+)',l).group(1),len(l)-len(l.lstrip())) for i,l in enumerate(L) if re.match(r'\s*(?:def|class)\s+\w+',l)]
    out=[]
    for n in names:
        hits=[d for d in defs if d[1]==n]
        for (ln,nm,ind) in hits:
            nxt=[d[0] for d in defs if d[0]>ln and d[2]<=ind]
            end=(nxt[0]-1) if nxt else len(L)
            out.append(f'{n}:{ln}-{end}')
        if not hits: out.append(f'{n}:?')
    print(f, ' '.join(out))
