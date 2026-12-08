import re
R='/Users/brock/GitHub/critical-thinking-ai/'
for l in open('/tmp/sel189/chunk1.txt'):
    l=l.strip()
    if not l: continue
    src=open(R+l).read()
    print('=====',l)
    m=re.match(r'\s*(?:#.*\n)*\s*("""|\'\'\')(.*?)\1',src,re.S)
    if m: print(m.group(2)[:1500])
    for ln in src.splitlines():
        if re.match(r'\s*(def test_|class |from |import )',ln): print('  ',ln.strip()[:150])
