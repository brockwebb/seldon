# RESULT: SEL-395, arnold has taken both answers, and seldon needs no change

- **The emitter is in arnold's main**, the same file as seldon's. No id there is over the limit.
- **Arnold's search now reads factory**, through a reference to seldon's settings.
- **One finding matters to seldon:** how records are chosen can hide other projects' records. I added it to the reading due on 14 January (SEL-382).

Recall used: arnold:2026-12-31_ARN-047_filings_21a5cb62_and_f1678a0e_are_answered_the_emit_py_that_limits_an_id_and_a_search_that_reads_factory_RESULT
**Addenda to the task:** none. **Parts:** A done. **Date:** 2026-12-31.

## What was applied

No code or setting in seldon changed: the answer reports what arnold did with seldon's two changes. I checked it against arnold's main at `19de75e1`:

| arnold's answer | Checked here |
|---|---|
| `governed/emit.py` is seldon's | same bytes; sha256 as `governed/TEMPLATE` says |
| 625 governed files, none over 208 bytes, longest 202 | 626 now, none over, longest 202; all 644 manifest ids as the function makes them |
| the search reads arnold, seldon, squiddy and factory | the same four; selection `lexical` |
| of 43 used records, `touch` hands over 15 and `lexical` 35 | 15 and 35 |
| 77 of 232 hits are factory's | 75 of 232; I did not look for the cause |

## What was not applied

- **`touch` stays seldon's selection.** Arnold's measure favours the older way, as arnold says, and it covers one project.
- **`seldon recall --json` still does not list the repositories read.** Arnold declined it and nothing here needs it.

## Filed

- **SEL-382 ADDENDUM 01** (`411eb110`, on main). SEL-382 is to say whether to cut the list of repositories if three projects never use
  another's records. All three choose by `touch`, which hands over few records to a task that cites little. So a zero could come
  from the selection and not from the list. The addendum asks the reading to tell the two apart.

## Checks

- `tests/test_a_governed_id_fits_the_catalog.py`: 6 passed. No other test was run, because no code changed.
- Where to look: `docs/evidence/sel395/check.md`.

**Outside Touches:** this RESULT, and the addendum above.

**AI use:** a Claude session wrote this. No person has reviewed it.
