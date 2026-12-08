import json,os
exec(open('/tmp/sel189/sizes.py').read().split("for i,r in enumerate")[0])
rest=rows[20:]
rest.sort(key=lambda x:-x[1])
chunks=[[],[],[],[]]
tot=[0,0,0,0]
for r in rest:
    i=tot.index(min(tot)); chunks[i].append(r[0]); tot[i]+=r[1]
for i,c in enumerate(chunks):
    open(f'/tmp/sel189/chunk{i}.txt','w').write('\n'.join(c)+'\n')
    print(i,tot[i],len(c))
