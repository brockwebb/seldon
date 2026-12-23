# SEL-282: what changed, measured before the fix

2026-12-23, on seldon-biblio release `076422bb` as served from the primary checkout (read only). squiddy at `fcb6b26f`.

## The index did not change

`corpus.db`, `corpus_rows.jsonl`, `dense/shards.jsonl` and `index_manifest.json` all carry the modification time
2026-11-11 23:35, and squiddy refuses to open a database or shard set that does not hash to the manifest. The encoder
and settings are pinned in `extract/control.yaml`, last changed 2026-11-09.

## The one receipt: AD-034 ADDENDUM 19, line 60, "mutual exclusion critical section"

The served search returned 49 rows to 2026-12-07 and 50 on 2026-12-23 (`state/prior_art_queries.jsonl`). The same ten-odd
documents come back in the same order; what differs is which rows a document's places hold.

## The change: squiddy `b60a3829` (SQ-240 Part A, 2026-12-20 02:29 EST)

On an index cut from the parse, squiddy keeps a document's best row and fills its other places with its best rows whose
block the segment rule admits (squiddy DN-050 R-229). seldon-biblio names no `block_kinds`, so it takes squiddy's default,
and `b60a3829` added `page` and `paragraph` to that default. The rule is read when the search runs. It is not recorded in
the release or its index manifest.

Put back in a scratch copy: `tools/probe_kits.py` ran every seldon-biblio receipt in `docs/design/AD-*` and `DN-*` (123
receipts, 122 queries, all naming this release), changing only the squiddy it imported.

| squiddy | receipts with a missing row |
|---|---:|
| `5e9e28bd`, the commit before `b60a3829` | 7 |
| `b60a3829` | 54 |
| `fcb6b26f`, today | 54 |

- `b60a3829` and today return the same rows for all 123, so nothing after it changed an answer.
- No receipt fails under both. The 7 are in notes written after the change (AD-034 ADDENDA 44 to 47, AD-037 ADDENDUM 18,
  AD-038 ADDENDA 30 and 31), so neither rule alone verifies every note.
- The order of the documents is the same under both rules for all 123.
- Today's squiddy with `block_kinds: [text, table, list]` set on the opened index returned the rows of `5e9e28bd` for 122 of 122
  queries. So the old search can be re-run exactly, and the old rows can come back.

The commits the task listed (squiddy `54e5d095`, `ae7cfa78`, `5c1602c2`; seldon's four) are not the cause.

The 54 are more than the task's 20: AD-036 19, AD-034 10, AD-038 8, AD-040 4, AD-041 4, AD-032 3, AD-033 2, AD-037 2, AD-013 1,
AD-031 1.

## The rebuild of the same release (`search_release`)

| compared with | queries with the same rows, of 122 |
|---|---:|
| the served search today | 0 |
| the served search before `b60a3829` | 0 |

105 of the 123 receipts had a missing row. seldon's `open_rebuilt` opened the release with no segment rule at all, so no
place was filled. This had not failed yet only because `076422bb` is still the served release. The next seldon-biblio release would
have sent every one of these receipts down that path. The library graph is cut from pages and has no segment rule, which is why its
rebuilt count (51 rows) never moved.
