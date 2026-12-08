import json, sys
by=json.load(open('/tmp/sel189/per_test.json'))
for pref in sys.argv[1:]:
    tot=0;n=0
    for f,L in by.items():
        if f.startswith('tests/'+pref):
            s=sum(x for x,_ in L); tot+=s; n+=len(L); print(' ',f,len(L),round(s,2))
    print(pref,n,round(tot,2))
