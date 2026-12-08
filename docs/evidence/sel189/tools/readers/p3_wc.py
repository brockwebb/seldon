import os
root='/Users/brock/GitHub/critical-thinking-ai'
for l in open('/tmp/sel189/chunk3.txt'):
    p=os.path.join(root,l.strip())
    print(sum(1 for _ in open(p)), l.strip())
