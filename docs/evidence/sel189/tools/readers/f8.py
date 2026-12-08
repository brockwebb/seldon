import json, yaml
y = yaml.safe_load(open('/Users/brock/GitHub/factory/seldon.yaml'))
p = json.load(open('/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/docs/evidence/sel189/data/factory_junit_profile.json'))
per = {f['file']: f for f in p['files_ranked']}
for s in y['dispatch']['gate']['slices']:
    fs = s['tests']
    print(s['name'], len(fs), 'tests', sum(per.get(f, {}).get('tests', 0) for f in fs),
          'seconds %.1f' % sum(per.get(f, {}).get('seconds', 0) for f in fs),
          'fac127 in' if 'tests/test_fac127.py' in fs else '')
