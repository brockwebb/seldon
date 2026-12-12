# RESULT: SEL-231, a prior-art search saves its receipts and a note cites them by reference; rows read and found off-topic have their own receipt

**Date:** 2026-12-12. **Task:** `cc_tasks/2026-12-12_SEL-231_a_prior_art_search_saves_its_receipts_and_rows_read_and_found_off_topic_have_their_own_form.md`
(task `0075548f`). No addenda (globbed: none exists).
**Recall used:** none. The hits were the task's own citations (DN-003, SEL-202R, AD-036-R40) or shared words only;
the constraint that shaped the store's place (no new `seldon.yaml` key, because the merging pass runs the old
release) came from SEL-114's record, which recall did not return.
**Spend:** 227,978 tokens at `part_complete` Part A (est. 0.9M), wall 2,528.9 s.
**Decision:** `docs/design/AD-036_ADDENDUM_30_a_receipt_is_saved_and_cited_by_reference_and_rows_read_and_found_off_topic_have_their_own_form.md`
(ADDENDUM 30 was free; AD-036-R62, R63, amendment 30.1 to R1). Records: `docs/decisions/register/pending/00001_*`
(R62), `00002_*` (R63), `00003_*` (R1 amend), filed by `docs/evidence/sel231/file_records.py`. AD-036 family verdict
`pass`, recorded (commit `98791e13`), every ADDENDUM 30 receipt `pass`.
**Evidence:** `docs/evidence/sel231/README.md`. Commit `2fb9c452`.

## What changed

- A search (CLI and MCP, both arms, and the record tier separately) saves its receipts as one JSON line in
  `state/prior_art_receipts.jsonl`, beside the query log. The line holds the id (first 16 hex of the sha256 of the
  receipt lines), the full sha256, the arm, the query and the receipt lines. The search prints
  `- saved receipt: <id>`. The same receipts saved again append nothing.
- `seldon prior-art verify` resolves `- saved receipt: <id>` to the saved lines. It checks that they still hash to the
  id, then re-runs each line as a copied receipt. A reference the store does not hold, or holds changed, fails as
  `release_unavailable` and names the store.
- `- read-none receipt: saved <id> | [graph <name> | ]reader <who> | rows <ids> | rows all <n>` passes only when its
  rows are exactly the saved graph receipt's rows (or the count is), and that receipt re-runs. It counts as a search
  that found nothing on the topic, so a "no prior art" sentence may stand beside it.
- The store is one of the append-only journals. It is merged by union (`hooks.append_only_paths`, `.gitattributes`;
  the dispatcher declares the line in each consumer on its next pass). It is committed with the log by the run, the
  sweep (`commit_leftovers`) and the reconciler's prior-art class (`reconcile.governed_paths`, `toil.machine_path`).

**Outside the declared Touches.** The search command (`seldon/commands/prior_art.py`: `run_search` saves, and
`saved_lines` prints). The union and reconciler sites (`seldon/core/hooks.py`, `reconcile.py`, `toil.py`,
`.gitattributes`): without them, two branches that each searched would conflict on the store at rebase. Four old
tests now pin one more committed path (`docs/evidence/sel231/README.md`, "Tests changed"). The decision records.

## Acceptance

- `check: python -m pytest tests/test_sel231_receipts_saved.py -q`: `23 passed in 34.73s`. On the base commit's
  package: `23 failed` (`docs/evidence/sel231/red_on_base.txt`).
- `check: test -f docs/evidence/sel231/README.md`: present.
- Every test file this change touches (30 files): `457 passed, 1 skipped in 333.62s`.

## Hypothesis, predicted and actual

The prediction was that a note's prior-art section stops growing with each search's row count. On DN-026 (actual,
`worked_example.json`): 12 copied receipts, 3,204 characters, become 2 lines, 147 characters. The note verifies
against factory's own corpora and graph with all 12 receipts `pass`. The refutation would be a saved reference that a
later verify cannot resolve although its search committed. The union declaration and the shared commit path prevent
that, and `test_the_store_is_an_append_only_journal_merged_by_union` pins them. The sensor is the verdict ledger: each
receipt's `saved` and `reader` are in `Verdict.as_payload`.

**Failure class:** first | seen before: first | cause: the search printed receipts but saved none (the query log
kept counts, not text), and the graph arm had no receipt form for "rows read, none on topic" (record: filing
`2e6adc3a` sections 1 and 2; factory DN-026 and DN-027 `## Prior art`) | change: removes the cause

## For factory

The return to `2e6adc3a`. Factory's two questions, answered (AD-036 ADDENDUM 30).

**When.** Use the new forms only once the seldon release factory runs carries this change. An older release reads
either line as an unknown receipt and fails the note. Check in the seldon repository, in a shell:

    python -m seldon release status

Until then, copying receipts by hand stays valid, and it stays valid after as well.

**1. Where a receipt lives, and how a note cites it.** Every `seldon prior-art search` (or the
`seldon_prior_art_search` MCP tool) run with factory as the calling project saves its receipts in factory's
`state/prior_art_receipts.jsonl`. The run commits that file with the query log. After the receipts, the search
prints one line:

    - saved receipt: 4836d86497532a2e

Put that line under `### Internal` for an internal search, or under `### External` for a graph search, in place of
the receipts it printed: one line per search per arm. Verify re-reads the saved text, checks its digest and re-runs
every receipt in it.

**2. Rows read, none on topic.** A graph search that returned rows also prints a template, one per graph that
answered:

    If its rows were read and none is on topic, write instead: - read-none receipt: saved e8f2f05732ca22f8 | graph factory-kg | reader <who read them> | rows all 27

Fill in the reader and put the line under `### External`, for example:

    - read-none receipt: saved e8f2f05732ca22f8 | graph factory-kg | reader factory coordinator FCT-20 | rows all 27

Verify fails the line if the count is not the saved receipt's row count. If you list row ids instead of `all <n>`, it
also fails on a listed row the search did not return or a returned row left out. A "no prior art" sentence may stand
beside the line. The verdict ledger records the reader.

**DN-026 and DN-027 need no edit.** Both were verified as committed, on the base commit's code and on this change,
and the results are identical receipt by receipt (`docs/evidence/sel231/factory_verify_*.json`):

- DN-026 passes, as it did.
- DN-027 fails, as it did before this change, with `missing: no ### External subsection (AD-036-R1)`: its graph
  receipts were left out. This change cannot repair that. Its 2026-12-09 searches were never saved, and the query
  log holds no receipt text.

Completing DN-027 is factory's choice. If it does, it is an addendum, never an edit (AD-036-R7). Re-run its two
queries on the graph arm and cite them in an `### External` section, as saved receipts or read-none receipts once
the release allows, or as copied receipts before.
