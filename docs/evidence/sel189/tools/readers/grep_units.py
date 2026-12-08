import os,re,sys
roots={'squiddy':'/Users/brock/GitHub/squiddy','seldon':'/Users/brock/GitHub/seldon','factory':'/Users/brock/GitHub/factory'}
terms=sys.argv[1:]
skip=('.git','node_modules','.venv','__pycache__','graphs','cc_tasks','handoffs','docs','logs','state','kit','.claude','governed')
for name,root in roots.items():
    hits={t:[] for t in terms}
    for d,ds,fs in os.walk(root):
        ds[:]=[x for x in ds if x not in skip and not x.startswith('.')]
        for f in fs:
            if not f.endswith(('.py','.sh','.yaml','.md')) : continue
            p=os.path.join(d,f)
            try: s=open(p,errors='ignore').read()
            except Exception: continue
            for t in terms:
                if re.search(t,s): hits[t].append(os.path.relpath(p,root))
    for t in terms:
        h=hits[t]
        print(f'{name} [{t}] {len(h)}: {h[:8]}')
