import os, sys, yaml
from pathlib import Path
sys.path.insert(0, os.getcwd())
import seldon.core.prior_art as pa
from squiddy import index as ix, exports
s = pa.settings(Path('.'), yaml.safe_load(open('seldon.yaml')))
for name in ('seldon-biblio', 'library'):
    lib = pa.Libraries(s).for_graph(name)
    g = lib.graph(); reg = Path(g.path('exports_dir')) / pa.EXPORT_REGISTER
    import re
    shas = [m.group(1) for m in re.finditer(r"`([0-9a-f]{16})`", reg.read_text())]
    for sha in shas[-4:]:
        c = pa.release_commit(reg, sha)
        try: out = ix.release_segment_rule(g, commit=c)
        except SystemExit as e: out = f"REFUSED {e}"
        print(name, ix.load_config(g).get('_text_of_record'), sha, (c or '')[:8], str(out)[:160])
