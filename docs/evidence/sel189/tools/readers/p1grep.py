import os,re
pats=["plain_http_urls","allowed_schemes","redirect_request","def descends","lineage.jsonl","ledger_last_event_id","allow_older","inbox_obtained_from","inbox_licence","title_similarity","ceiling_calls","ceiling_wall","ClaimLink","span_subject","review.exclude","exclude_pins","/Users/","embedding_cache","clopper","kludges.yaml","KLUDGE:","first_page","SIGKILL","served_release","install_release","instrument row","_open_bytes","off_allowlist","writing_rules","em dash","sys.path.insert"]
B='/Users/brock/GitHub/'
res={p:{} for p in pats}
for r in ['squiddy','seldon','factory']:
    for dp,dn,fn in os.walk(B+r):
        dn[:]=[d for d in dn if d not in ('.venv','.git','worktrees','node_modules','__pycache__','site-packages','.claude')]
        for f in fn:
            if not f.endswith(('.py','.sh','.yaml')): continue
            path=os.path.join(dp,f)
            try: s=open(path,errors='ignore').read()
            except: continue
            for p in pats:
                if p in s: res[p].setdefault(r,[]).append(path[len(B):])
for p in pats:
    print('==',p)
    for r,l in res[p].items():
        nt=[x for x in l if '/tests/' not in x]
        print('  ',r,len(l),(nt or l)[:3])
