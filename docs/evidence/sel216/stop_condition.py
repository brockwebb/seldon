"""SEL-216 stop-condition measurement: would a departure refusal at registration refuse machine-written tasks?

Reads /tmp/sel216/rows.jsonl (`seldon qc spend-points --rows`), classes each row's task file by who wrote its Spend
line (a return's default header, a verdict-work filing, otherwise authored), and counts, per candidate rule, how many
past registrations of each kind would have been refused.
"""
import json, sys, re, statistics as st, math, os
from collections import defaultdict, Counter
from pathlib import Path

root = sys.argv[1]
sys.path.insert(0, root)
os.chdir(root)
from seldon.config import load_project_config
from seldon.core import recall_audit as RA

cfg = load_project_config()
repos = RA.registered_repositories(Path('.'), cfg)
rows = [json.loads(l) for l in open('/tmp/sel216/rows.jsonl')]


def kind(r):
    p = Path(repos.get(r['repository'], '')) / (r['source_file'] or '')
    try:
        t = p.read_text(errors='replace')
    except Exception:
        return 'unreadable'
    m = re.search(r'^\*\*Spend:\*\*(.*)$', t, re.M)
    s = m.group(1) if m else ''
    if 'applying a change another repository landed' in s:
        return 'return'
    if 'measured verdict runs' in s:
        return 'verdict_work'
    if re.search(r'^\*\*Kind:\*\*\s*return', t, re.M):
        return 'return'
    head = t[:1500]
    if 'no model wrote this file' in head or re.search(r'Generated from templates/', head):
        return 'tick_template'
    return 'authored'


def q(v, p):
    v = sorted(v)
    k = max(1, math.ceil(p * len(v)))
    return v[k - 1]


used = [r for r in rows if r.get('ratio')]
for r in used:
    r['k'] = kind(r)
print('rows', len(rows), 'with a ratio', len(used), 'kinds', dict(Counter(r['k'] for r in used)))
bycls = defaultdict(list)
for r in used:
    bycls[r['class']].append(r)

print('\nreturns, newest 15:')
rets = [r for r in used if r['k'] == 'return']
for r in sorted(rets, key=lambda r: r['finished_at'])[-15:]:
    print(' ', r['finished_at'][:10], r['repository'], r['class'], r['estimate'], r['actual'], (r['source_file'] or '')[:80])
print('returns by repository/class:', dict(Counter((r['repository'], r['class']) for r in rets)))

MIN_N = 30
med = {c: q([r['actual'] for r in rs], .5) for c, rs in bycls.items() if len(rs) >= MIN_N}
p80 = {c: q([r['actual'] for r in rs], .8) for c, rs in bycls.items() if len(rs) >= MIN_N}
sdl = {c: st.stdev([math.log(r['ratio']) for r in rs]) for c, rs in bycls.items() if len(rs) >= MIN_N}
print('\nclass sd of ln(actual/estimate):', {c: round(v, 3) for c, v in sdl.items()})
print('\nwould be refused (departure = max(own/computed, computed/own) > tolerance), classes with n >= 30:')
for name, comp in (('median actual', med), ('p80 actual', p80)):
    for tolname in ('2x', 'e^sd(class)', '3x', 'e^2sd(class)'):
        cnt, tot, bycl = Counter(), Counter(), Counter()
        for r in used:
            c = r['class']
            if c not in comp:
                continue
            tol = {'2x': 2.0, '3x': 3.0, 'e^sd(class)': math.exp(sdl[c]), 'e^2sd(class)': math.exp(2 * sdl[c])}[tolname]
            dep = max(r['estimate'] / comp[c], comp[c] / r['estimate'])
            tot[r['k']] += 1
            if dep > tol:
                cnt[r['k']] += 1
                if r['k'] != 'authored':
                    bycl[(r['k'], c)] += 1
        print(f"  computed={name:13s} tolerance={tolname:12s} " + ", ".join(f"{k} {cnt[k]}/{tot[k]}" for k in sorted(tot))
              + f"; machine-written refused by (kind, class) {dict(bycl)}")

print('\nmachine-written Spend lines by kind and class (estimate: count):')
for (k, c), n in sorted(Counter((r['k'], r['class']) for r in used if r['k'] != 'authored').items()):
    ests = Counter(r['estimate'] for r in used if r['k'] == k and r['class'] == c)
    print(f"  {k:14s} {c:6s} n={n:4d} estimates {dict(ests.most_common(4))}"
          + (f"  class median actual {med[c]}" if c in med else ''))
