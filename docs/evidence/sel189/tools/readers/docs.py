import sys,os,ast
d=sys.argv[1]; names=sys.argv[2:]
if not names: names=sorted(f[:-3] for f in os.listdir(d) if f.endswith('.py'))
for n in names:
    p=os.path.join(d,n+'.py')
    try:
        doc=ast.get_docstring(ast.parse(open(p).read())) or ''
    except Exception as e: doc='ERR '+str(e)
    print('==',n,':',' '.join(doc.split())[:300])
