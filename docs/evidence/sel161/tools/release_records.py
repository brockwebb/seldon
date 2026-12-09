"""SEL-161 step 1: read seldon's release_* records and name what made the roll-backs."""
import collections
import subprocess
import sys
from pathlib import Path

from seldon.core.events import read_events

repo = Path(sys.argv[1])
ev = read_events(repo)
print('events', len(ev))
types = collections.Counter(e.get('event_type') for e in ev if str(e.get('event_type', '')).startswith('release_'))
print(types)
rb = [e for e in ev if e.get('event_type') == 'release_rolled_back']
for e in rb[:5] + rb[-3:]:
    print(e['timestamp'], e.get('actor'), e.get('authority'), e['payload'])
shas = collections.Counter()
for e in rb:
    for k in ('from', 'to'):
        s = e['payload'].get(k)
        if s:
            shas[s] += 1


def iscommit(s):
    return subprocess.run(['git', '-C', str(repo), 'cat-file', '-e', s + '^{commit}'],
                          capture_output=True).returncode == 0


print('distinct shas', len(shas), 'real commits', sum(iscommit(s) for s in shas))
print('sample shas', list(shas)[:6])
print(collections.Counter(e['timestamp'][:10] for e in rb))
pr = [e for e in ev if e.get('event_type') == 'release_promoted']
print('promoted total', len(pr), collections.Counter(e['timestamp'][:10] for e in pr))
print('promoted by', collections.Counter((e.get('actor'), e['payload'].get('by')) for e in pr))
print('promoted to real commit', sum(iscommit(e['payload']['to']) for e in pr))
for e in pr[-5:]:
    print(e['timestamp'], e['payload'].get('from', '')[:10], '->', e['payload'].get('to', '')[:10])
