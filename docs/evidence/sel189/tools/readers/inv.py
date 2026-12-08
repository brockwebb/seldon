import subprocess, os, json, re
R='/Users/brock/GitHub/critical-thinking-ai'
files=[]
for d,_,fs in os.walk(R+'/scripts'):
    if '__pycache__' in d: continue
    for f in sorted(fs):
        if f.endswith('.pyc'): continue
        files.append(os.path.relpath(os.path.join(d,f),R))
files.sort()
# add commits (oldest last in log; keep the oldest)
added={}
cur=None
log=subprocess.run(['git','-C',R,'log','--diff-filter=A','--name-only','--format=@@%cs %s','--','scripts'],capture_output=True,text=True).stdout
for line in log.split('\n'):
    if line.startswith('@@'): cur=line[2:]
    elif line.strip(): added[line.strip()]=cur
last={}
log=subprocess.run(['git','-C',R,'log','--name-only','--format=@@%cs','--','scripts'],capture_output=True,text=True).stdout
for line in log.split('\n'):
    if line.startswith('@@'): cur=line[2:]
    elif line.strip() and line.strip() not in last: last[line.strip()]=cur
# caller corpus
tracked=subprocess.run(['git','-C',R,'ls-files'],capture_output=True,text=True).stdout.split('\n')
texts={}
for t in tracked:
    if not t or t.startswith('graphs/'): continue
    p=os.path.join(R,t)
    try:
        if os.path.getsize(p)>3_000_000: continue
        texts[t]=open(p,errors='ignore').read()
    except Exception: pass
out=[]
for rel in files:
    p=os.path.join(R,rel)
    txt=open(p,errors='ignore').read()
    n=txt.count('\n')+(0 if txt.endswith('\n') or not txt else 1)
    base=os.path.basename(rel); stem=os.path.splitext(base)[0]
    key=base if len(stem)<6 or stem in ('run','main','config','check','common','lib') else stem
    # prefer path-ish match for generic names
    pat=rel if stem in ('run','main','config','check','common','lib','__init__','plan','README') else key
    refs=[t for t,s in texts.items() if t!=rel and pat in s]
    lines=txt.split('\n')
    doc=' | '.join(l.strip() for l in lines[:40] if l.strip())
    out.append(dict(rel=rel,n=n,add=added.get(rel,''),last=last.get(rel,''),pat=pat,
        refs_tests=[r for r in refs if r.startswith('tests/')],
        refs_scripts=[r for r in refs if r.startswith('scripts/')],
        refs_other=[r for r in refs if not r.startswith(('tests/','scripts/','cc_tasks/','handoffs/','logs/'))],
        refs_cc=len([r for r in refs if r.startswith(('cc_tasks/','handoffs/','logs/'))]),
        doc=doc[:1200]))
json.dump(out,open('/tmp/sel189/inv.json','w'),indent=1)
print(len(out), sum(1 for o in out if not o['add']))
