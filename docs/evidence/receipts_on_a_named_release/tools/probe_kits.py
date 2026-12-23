"""Run as: PYTHONPATH=<a squiddy checkout> python probe_kits.py out.json. Every seldon-biblio graph receipt in AD-* and DN-* notes, by the served search of that squiddy."""
import sys, json, os, time
from pathlib import Path
sys.path.insert(0, os.getcwd())
import yaml, squiddy, seldon.core.prior_art as pa
s = pa.settings(Path('.'), yaml.safe_load(open('seldon.yaml')))
libs = pa.Libraries(s)
out = {'squiddy': squiddy.__file__, 'seldon': pa.__file__, 'receipts': []}
rs = []
for fam in ('AD-','DN-'):
    for f in sorted(Path('docs/design').glob(fam+'*.md')):
        for r in [x for rs_ in pa.parse_note(f).subsections.values() for x in pa.resolve_saved(rs_, s)]:
            if r.kind in ('graph','library') and r.graph == 'seldon-biblio': rs.append((f.name, r))
lib = libs.for_graph('seldon-biblio')
t=time.time(); cache={}
for n, r in rs:
    if r.query not in cache: cache[r.query] = lib.search(r.query)
    res = cache[r.query]; got=set(res['rows'])
    out['receipts'].append({'note': n, 'line': r.line, 'query': r.query, 'cited': len(r.rows), 'same_release': res['sha256']==r.sha256,
        'returned': len(res['rows']), 'missing':[x for x in r.rows if x not in got], 'rows': res['rows'], 'cited_rows': r.rows})
out['seconds']=round(time.time()-t,1)
json.dump(out, open(sys.argv[1],'w'), indent=1)
bad=[x for x in out['receipts'] if x['missing']]
print(out['squiddy'], len(out['receipts']), 'receipts', len(bad), 'with missing rows', out['seconds'],'s')
for x in bad: print(' ', x['note'][:20], x['line'], x['query'][:50], x['cited'], x['returned'], x['missing'][:3])
