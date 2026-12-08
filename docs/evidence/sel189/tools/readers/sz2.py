import os
r='/Users/brock/GitHub/critical-thinking-ai/'
for l in open('/tmp/sel189/chunk2.txt'):
    p=l.strip()
    if p: print(p, sum(1 for _ in open(r+p)))
