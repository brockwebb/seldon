import json,sys
inv=json.load(open('/tmp/sel189/inv.json'))
for o in inv:
    if not o['rel'].startswith(sys.argv[1]): continue
    parts=o['rel'].split('/'); d=parts[1]
    ext=[c[8:] for c in o['live_callers'] if not c.startswith(f'scripts/{d}/')]
    own=[c.split('/')[-1] for c in o['live_callers'] if c.startswith(f'scripts/{d}/')]
    print(o['rel'][8:], 'S' if o['spent'] else '', 'K' if o['kludge'] else '', 'T:',[t[6:] for t in o['live_tests']][:3], 'own:',own[:3],'ext:',ext[:5])
