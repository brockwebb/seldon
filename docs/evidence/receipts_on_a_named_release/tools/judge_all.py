"""argv[1]: served|rebuilt. Every seldon-biblio graph receipt in seldon's notes, judged by the fixed _verify_library_one; nothing logged to the repo."""
import sys, json, os, collections, dataclasses, tempfile, time
from pathlib import Path
sys.path.insert(0, os.getcwd())
import yaml, seldon.core.prior_art as pa
mode=sys.argv[1]
s = pa.settings(Path('.'), yaml.safe_load(open('seldon.yaml')))
pa.log_query=lambda s_,rec: runs.append(rec); runs=[]
lib = pa.Libraries(s).for_graph('seldon-biblio')
rs=[r for f in sorted(Path('docs/design').glob('*.md')) for sub in pa.parse_note(f).subsections.values()
    for r in pa.resolve_saved(sub, s) if r.kind=='graph' and r.graph=='seldon-biblio']
if mode=='rebuilt':
    real=lib.search
    lib.search=lambda q,k=None:{"query":q,"release":"newer","sha256":"f"*64,"rows":[],"index":"served"}
t=time.time(); pa._verify_library_one(rs, s, lib)
print(mode, len(rs), dict(collections.Counter(r.status for r in rs)), 'runs under an earlier rule', sum('segment_rule' in x for x in runs), round(time.time()-t),'s')
for r in rs:
    if r.status not in pa.NOT_FAILING: print('  FAIL', r.source, r.line, r.detail[:200])
lib.close()
