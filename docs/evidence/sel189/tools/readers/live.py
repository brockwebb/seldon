import subprocess, os, json, re, ast
R='/Users/brock/GitHub/critical-thinking-ai'
inv=json.load(open('/tmp/sel189/inv.json'))
tracked=subprocess.run(['git','-C',R,'ls-files'],capture_output=True,text=True).stdout.split('\n')
codes={}
for t in tracked:
    if not t: continue
    if t.startswith(('tests/','scripts/')) or t in ('seldon.yaml','pytest.ini') or (t.startswith('graphs/') and t.endswith(('.yaml','.mk','.sh','.py')) and os.path.getsize(os.path.join(R,t))<500000):
        p=os.path.join(R,t)
        try: s=open(p,errors='ignore').read()
        except Exception: continue
        consts=[]
        if t.endswith('.py'):
            try:
                tree=ast.parse(s)
                docs=set()
                for node in ast.walk(tree):
                    if isinstance(node,(ast.Module,ast.FunctionDef,ast.ClassDef,ast.AsyncFunctionDef)) and node.body and isinstance(node.body[0],ast.Expr) and isinstance(getattr(node.body[0],'value',None),ast.Constant):
                        docs.add(id(node.body[0].value))
                for node in ast.walk(tree):
                    if isinstance(node,ast.Constant) and isinstance(node.value,str) and id(node) not in docs: consts.append(node.value)
                    elif isinstance(node,(ast.Import,ast.ImportFrom)):
                        consts += [a.name for a in node.names] + ([node.module] if isinstance(node,ast.ImportFrom) and node.module else [])
            except Exception:
                consts=[l for l in s.split('\n') if not l.strip().startswith('#')]
        else:
            consts=[l for l in s.split('\n') if not l.strip().startswith('#')]
        codes[t]='\n'.join(consts)
for o in inv:
    rel=o['rel']; parts=rel.split('/'); fn=parts[-1]; stem=os.path.splitext(fn)[0]
    d=parts[1] if len(parts)>=3 else None
    live=[]
    for t,s in codes.items():
        if t==rel: continue
        if rel in s or '/'.join(parts[1:]) in s: live.append(t); continue
        if d:
            same=t.startswith(f'scripts/{d}/')
            if (same or d in s) and (fn in s or re.search(r'(^|\n)'+re.escape(stem)+r'(\n|$)',s)): live.append(t)
        else:
            if fn in s or re.search(r'(^|\n)'+re.escape(stem)+r'(\n|$)',s): live.append(t)
    o['live_tests']=[x for x in live if x.startswith('tests/')]
    o['live_callers']=[x for x in live if not x.startswith('tests/')]
    txt=open(os.path.join(R,rel),errors='ignore').read()
    o['spent']=bool(re.search(r'\bSPENT\b',txt[:3000]))
    o['kludge']='# KLUDGE:' in txt
json.dump(inv,open('/tmp/sel189/inv.json','w'),indent=1)
print(sum(1 for o in inv if o['live_tests']), sum(1 for o in inv if o['live_callers']), sum(o['spent'] for o in inv))
