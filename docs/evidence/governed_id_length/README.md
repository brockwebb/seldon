# The length of a governed document's id (SEL-369, seldon:986eb735)

A squiddy kit that holds SQ-305 refuses to catalog a new id over 208 bytes (`squiddy/manifest.py` `MAX_ID_BYTES`). `doc_id_for`
in `governed/emit.py` now keeps every id within that. An id that fits is the same as before.

`count.py` made every number here. It only reads: it enumerates with `governed/catalog_governed.py`'s own `governed_files` and
makes each id with `doc_id_for`.

## Seldon, 2026-12-29, at `8f3b4dda`

| | Before | After |
|---|---:|---:|
| Governed files | 1,558 | 1,558 |
| **Ids over 208 bytes** | **32** | **0** |
| **Ids that two files share** | **0** | **0** |
| Longest id, bytes | 256 | 208 |
| Long ids equal to `squiddy.exports.fit_name(id, 208)` | | 32 of 32 |
| Manifest entries whose id is not what `doc_id_for` makes from `source_url` | 0 of 179 | 0 of 179 |

`fit_name` was read from squiddy's main at `8998c03f`. The filing says the longest id in the manifest is 179; 179 is the number of
entries, and the longest id has 123 bytes. Nothing turns on it.

    git -C ../squiddy show main:squiddy/exports.py > /tmp/exports.py
    python docs/evidence/governed_id_length/count.py --kit /tmp/exports.py

## The two copies, the same day, with their own `emit.py` (the old one)

| | Governed files | Ids over 208 | Shared ids | Longest | Manifest entries |
|---|---:|---:|---:|---:|---:|
| arnold, `4ec0bf99` | 596 | 0 | 0 | 202 | 616 |
| squiddy, `8998c03f` | 1,273 | 0 | 0 | 191 | 561 |

In both, every manifest id is what `doc_id_for` makes from the entry's `source_url`.

## Who else makes this id from a path

Nobody. Searched in the tracked code of `seldon/`, `governed/`, `graphs/` and `scripts/`: callers of `doc_id_for`, every function
that turns text into a slug, and every place that replaces `/` or strips a suffix.

- `governed/catalog_governed.py` is the one caller, and imports `doc_id_for`.
- `governed/emit.py` (`document_index`), `seldon/core/recall.py` (`_manifest_paths`) and `seldon/core/governed.py` read the id
  from the manifest or the ledger, and match by `source_url` or `path`.
- `governed/Makefile` passes the id a person types (`ID=`). For a long file that is the id in the manifest, not the whole slug.
- The other slug functions name decisions, sections, task files and works, not governed documents.
- No code takes an id apart in a way a `-` would break: the separators inside a node's key are `#`, `!`, `@` and `~`.
