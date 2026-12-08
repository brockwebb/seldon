import subprocess, os, json, re
R='/Users/brock/GitHub/critical-thinking-ai'
inv=json.load(open('/tmp/sel189/inv.json'))
tracked=subprocess.run(['git','-C',R,'ls-files'],capture_output=True,text=True).stdout.split('\n')
code={}
for t in tracked:
    if not t: continue
    if t.startswith(('tests/','scripts/')) or t in ('seldon.yaml','pytest.ini','README.md','CLAUDE.md') or (t.startswith('graphs/') and t.endswith(('.yaml','.yml','.mk','.sh','.py')) and os.path.getsize(os.path.join(R,t))<500000):
        try: code[t]=open(os.path.join(R,t),errors='ignore').read()
        except Exception: pass
for o in inv:
    rel=o['rel']; parts=rel.split('/')
    stem=os.path.splitext(parts[-1])[0]
    pats=[rel, '/'.join(parts[1:])]
    if len(parts)>=3:
        d=parts[1]
        pats+= [f'{d}.{stem}', f'"{d}", "{parts[-1]}"', f"'{d}', '{parts[-1]}'", f'"{d}" / "{parts[-1]}"', f'{d}/{parts[-1]}']
    else:
        pats+=[f'import {stem}', f'from {stem}', parts[-1]]
    tests=[];callers=[]
    for t,s in code.items():
        if t==rel: continue
        hit=any(p in s for p in pats)
        if not hit and len(parts)>=3:
            d=parts[1]
            # same dir sibling referencing by bare filename
            if t.startswith(f'scripts/{d}/') and (parts[-1] in s or re.search(r'\b(import|from) +'+re.escape(stem)+r'\b',s)): hit=True
            # test referencing dir and filename separately
            if t.startswith('tests/') and d in s and re.search(r'["\']'+re.escape(parts[-1])+r'["\']',s): hit=True
        if hit:
            (tests if t.startswith('tests/') else callers).append(t)
    o['tests_exact']=tests; o['callers']=callers
json.dump(inv,open('/tmp/sel189/inv.json','w'),indent=1)
print(sum(1 for o in inv if o['tests_exact']), sum(1 for o in inv if not o['tests_exact'] and not o['callers']))
