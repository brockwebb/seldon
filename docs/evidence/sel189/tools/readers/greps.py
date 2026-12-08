import os, re, sys
roots={'squiddy':'/Users/brock/GitHub/squiddy/squiddy','squiddy_tests':'/Users/brock/GitHub/squiddy/tests','seldon':'/Users/brock/GitHub/seldon/seldon','factory':'/Users/brock/GitHub/factory'}
terms=sys.argv[1:]
for name,root in roots.items():
    for dp,dn,fn in os.walk(root):
        dn[:]=[d for d in dn if d not in ('.git','.venv','node_modules','__pycache__','.claude','graphs','logs')]
        for f in fn:
            if not f.endswith('.py'): continue
            p=os.path.join(dp,f)
            try: s=open(p,errors='replace').read()
            except Exception: continue
            for t in terms:
                if re.search(t,s):
                    print(name,t,p.replace('/Users/brock/GitHub/',''))
