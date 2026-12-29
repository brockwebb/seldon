"""SEL-369: the ids a repository's governed files make, read-only.

    python docs/evidence/governed_id_length/count.py [<checkout>] [--emit <emit.py>] [--kit <squiddy's exports.py>]

Reads `governed/config.yaml` for the directories, enumerates with that checkout's own `catalog_governed.governed_files`,
and makes each id with `doc_id_for` of `--emit` (default: the checkout's own). It writes nothing and imports no kit.
`--kit` compares each long id with that file's `fit_name(whole id, 208)`.
"""
import argparse
import collections
import importlib.util
import sys
from pathlib import Path

import yaml

sys.dont_write_bytecode = True
LIMIT = 208  # squiddy/manifest.py MAX_ID_BYTES


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ap = argparse.ArgumentParser()
ap.add_argument("checkout", nargs="?", default=".")
ap.add_argument("--emit")
ap.add_argument("--kit")
a = ap.parse_args()
root = Path(a.checkout).resolve()
emit = load(Path(a.emit) if a.emit else root / "governed/emit.py", "emit_counted")
cat = load(root / "governed/catalog_governed.py", "catalog_counted")
domain = yaml.safe_load((root / "governed/config.yaml").read_text(encoding="utf-8"))["domain"]
rels = [p.relative_to(root).as_posix() for p, _k in cat.governed_files(root, domain["governed_directories"])]
size = lambda s: len(s.encode("utf-8"))
ids = {r: emit.doc_id_for(r) for r in rels}
whole = {r: emit.slug(r.rsplit(".", 1)[0]) for r in rels}
shared = [i for i, n in collections.Counter(ids.values()).items() if n > 1]
over = sorted((size(i), r) for r, i in ids.items() if size(i) > LIMIT)
print(f"governed files: {len(rels)}")
print(f"ids over {LIMIT} bytes: {len(over)}")
print(f"ids that two files share: {len(shared)}")
print(f"longest id: {max(map(size, ids.values()))} bytes")
print(f"ids that differ from the whole slug: {sum(ids[r] != whole[r] for r in rels)}")
docs = yaml.safe_load((root / "governed/corpus/manifest.yaml").read_text(encoding="utf-8"))["documents"]
moved = [d["id"] for d in docs if emit.doc_id_for(d["source_url"]) != d["id"]]
print(f"manifest entries: {len(docs)}, longest id {max(size(d['id']) for d in docs)} bytes, "
      f"id not what doc_id_for makes from source_url: {len(moved)}")
for n, r in over:
    print(f"  {n}  {r}")
for i in moved:
    print(f"  moved: {i}")
if a.kit:
    fit = load(Path(a.kit), "kit_exports").fit_name
    long = [r for r in rels if size(whole[r]) > LIMIT]
    print(f"long ids equal to fit_name(id, {LIMIT}): {sum(ids[r] == fit(whole[r], LIMIT) for r in long)} of {len(long)}")
