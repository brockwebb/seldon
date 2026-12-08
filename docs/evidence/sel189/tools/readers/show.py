import json,sys
out=json.load(open('/tmp/sel189/inv.json'))
pref=sys.argv[1]; w=int(sys.argv[2]) if len(sys.argv)>2 else 300
for o in out:
    if o['rel'].startswith(pref):
        print('##',o['rel'],o['n'],'|',o['add'],'| last',o['last'],'| tests',o['refs_tests'][:3],'| scripts',[r for r in o['refs_scripts'] if not r.startswith('scripts/'+o['rel'].split('/')[1])][:3],'| other',o['refs_other'][:3],'| cc',o['refs_cc'])
        print('   ',o['doc'][:w])
