import subprocess, json
R = '/Users/brock/GitHub/squiddy'
out = subprocess.run(['git', '-C', R, 'log', '--since=2026-11-26', '--diff-filter=A', '--name-only', '--format=', '--', 'tests'],
                     capture_output=True, text=True).stdout.split()
added = sorted(set(f for f in out if f.split('/')[-1].startswith('test_') and f.endswith('.py')))
d = json.load(open('/tmp/sel189/markers.json'))
rows = {r[0]: r for r in d['rows']}
heavy = ['subprocess', 'python_m_cli', 'git_repo', 'graph_build', 'pipeline_run', 'nested_pytest',
         'encoder_model', 'network', 'kill_signal', 'sleep_timeout', 'neo4j']
tot = 0; kinds = {}
present = [f for f in added if f in rows]
print('test files added since 2026-11-26:', len(added), 'still present', len(present),
      'test functions', sum(rows[f][1] for f in present))
for k in heavy + ['graph_fixture', 'real_tree']:
    fs = [f for f in present if rows[f][3][k]]
    print(f'{k:14s} files={len(fs):3d} tests={sum(rows[f][1] for f in fs):4d}')
allfs = [r for r in d['rows']]
print('whole suite now: files', len(allfs), 'functions', sum(r[1] for r in allfs))
