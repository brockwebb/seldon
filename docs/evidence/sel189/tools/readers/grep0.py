import os, re, sys
ROOTS = ['/Users/brock/GitHub/squiddy', '/Users/brock/GitHub/seldon', '/Users/brock/GitHub/factory']
TERMS = sys.argv[1:]
SKIP = {'.git', '.venv', 'node_modules', '__pycache__', '.claude', 'docs', 'cc_tasks', 'handoffs', 'tests', 'state'}
hits = {t: {} for t in TERMS}
for root in ROOTS:
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in SKIP and not x.startswith('.')]
        for f in fs:
            if not f.endswith('.py'):
                continue
            p = os.path.join(d, f)
            try:
                t = open(p, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            for term in TERMS:
                if term in t:
                    hits[term].setdefault(root.rsplit('/', 1)[1], []).append(p.replace(root + '/', ''))
for term in TERMS:
    print('==', term)
    for k, v in hits[term].items():
        print('  ', k, len(v), v[:4])
