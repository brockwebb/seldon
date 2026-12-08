import os
R='/Users/brock/GitHub/critical-thinking-ai/'
for l in open('/tmp/sel189/chunk1.txt'):
    l=l.strip()
    if l: print(l, sum(1 for _ in open(R+l)))
