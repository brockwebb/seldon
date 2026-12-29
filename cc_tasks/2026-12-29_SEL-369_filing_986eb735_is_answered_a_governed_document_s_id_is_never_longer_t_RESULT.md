# RESULT: SEL-369, governed ids too long for the catalog: 32 before, 0 after

1. **Too long: 32 of 1,558 governed files before, 0 after.** No two files share an id. The longest was 256 bytes and is now 208.
2. **No cataloged id changed.** All 179 ids in the manifest are still what `doc_id_for` makes from their paths; none differed before either.
3. **Filed in arnold (`21a5cb62`) and squiddy (`60c90e20`):** each is asked to take the same `emit.py`. Neither has an id over the limit today (longest 202 and 191), so neither is urgent.

**Task:** `cc_tasks/2026-12-29_SEL-369_filing_986eb735_is_answered_a_governed_document_s_id_is_never_longer_t.md` (`f51ee66a`). There were no addenda.
**Branch:** `worktree-tranquil-seeking-hopcroft`.
Recall used: none

## For squiddy

Seldon's emitter now keeps every document id within 208 bytes, by the rule of your `fit_name`: all 32 long ids equal `squiddy.exports.fit_name(id, 208)` as it stands on your main at `8998c03f`. The commit is `339ea185` on this task's branch; the merge gives it another sha, and the file's git blob stays `253cc090`.

**Seldon's pin has not moved** (`627da340`). No catalog, admission or sweep was run.

One figure in your filing was off: 179 is how many entries seldon's manifest has. Its longest id is 123 bytes. That changes nothing you asked for.

## What was built

- `governed/emit.py`: `doc_id_for` shortens an id over `MAX_DOC_ID_BYTES` to its first 199 bytes, `-`, and 8 hex of the whole id's sha256. An unshortened id never holds a `-`, so the two kinds cannot collide.
- `tests/test_a_governed_id_fits_the_catalog.py`: six tests. Four failed before the change. The other two hold what must not change (an id of exactly 208, and the cataloged ids) and passed before and after.
- With `tests/test_governed.py`: 203 passed.

## Who else makes this id from a path

Nobody. `governed/catalog_governed.py` is the one caller. Recall, the importer and the emitter's own index read the id from the manifest or the ledger. `make admit ID=` takes the id a person types, so for a long file that is the id in the manifest.

## Carrying the change to the copies

No step in seldon does it. `governed/TEMPLATE` in each copy records a sha256 per file, but no program reads it, so I filed. Each filing also asks for that file's `emit.py` line to change. The copies' `config.yaml` has already drifted from seldon's; the filings say so and do not ask for it.

## Where to look

- `docs/evidence/governed_id_length/README.md`: the counts and the search. `count.py` beside it repeats them on any of the three checkouts, and only reads.

## Outside Touches

Nothing in this repository. The two filings are in arnold and squiddy.
