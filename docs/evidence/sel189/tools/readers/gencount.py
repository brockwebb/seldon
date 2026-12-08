import os, re, collections
B='/Users/brock/GitHub/critical-thinking-ai/tests/'
pat=re.compile(r"""["'](scripts/[\w/]+\.py)["']\s*,\s*["'](--check|check|plan)["']|\[\s*(?:PY|py|sys\.executable)\s*,\s*(?:str\(ROOT\s*/\s*)?["'](scripts/[\w/]+\.py)["']\)?\s*,\s*["'](--check|check|plan)["']""")
c=collections.defaultdict(set)
for f in os.listdir(B):
    if not f.endswith('.py'): continue
    s=open(B+f).read()
    for m in pat.finditer(s):
        c[m.group(1) or m.group(3)].add(f)
for k,v in sorted(c.items(),key=lambda x:-len(x[1])):
    if len(v)>1: print(k,len(v),sorted(v))
