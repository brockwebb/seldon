import os
R='/Users/brock/GitHub/critical-thinking-ai/'
for l in open('/tmp/sel189/chunk0.txt'):
    p=l.strip(); t=open(R+p).read()
    print(p, len(t.splitlines()))
