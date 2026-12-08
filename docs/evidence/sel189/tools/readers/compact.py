import json,sys,re
out=json.load(open('/tmp/sel189/inv.json'))
pref=sys.argv[1]; w=int(sys.argv[2])
for o in out:
    if not o['rel'].startswith(pref): continue
    d=o['rel'].split('/')[1]
    ext=[r for r in o['callers'] if not r.startswith('scripts/'+d+'/')]
    doc=re.sub(r'^(#!\S+ \| )','',o['doc'])
    print(f"{o['rel'][8:]} {o['n']}L T{len(o['tests_exact'])} C{len(o['callers'])}/{len(ext)} | {o['add'][:10]} {o['last']} | {doc[:w]}")
