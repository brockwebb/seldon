import json
p=json.load(open('/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/docs/evidence/sel189/data/factory_junit_profile.json'))
print({k:v for k,v in p.items() if k!='files_ranked'})
for i,f in enumerate(p['files_ranked'][:40]):
    print(i+1,f['file'],f['tests'],f['seconds'])
