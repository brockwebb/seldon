# SEL-292: filings fb2498b3 and f4264d8e are answered: a search reads the segment rule its release recorded, and a text that claims were cut from is found by its hash after a new reading replaces it

**Status:** proposed
**Author:** `seldon cc return`, 2026-12-24, for squiddy SQ-260 (94bf178f), which answered squiddy:fb2498b3 (AD-036-R16).
**Returns:** squiddy:94bf178f-115e-49cc-8e54-bf6a55de08a7 (SQ-260)
**After:** squiddy:94bf178f
**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own. No qc.spend_points is stored in this project's seldon.yaml, so this constant stands for the class `return` (SEL-225).
**Network:** none beyond git.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Parts:** A 1.00.
**Exclusive:** no
**Touches:** docs/evidence/sel292/

squiddy:fb2498b3 (fb2498b3) was filed into squiddy; squiddy task SQ-260 (94bf178f) answered it. This task is that answer's return, filed by the answering task rather than pasted by hand (AD-036-R16).

## What landed, and where

- The answering task: `squiddy/cc_tasks/2026-12-24_SQ-260_filings_fb2498b3_and_f4264d8e_are_answered_a_search_reads_its_releases_segment_rule_and_a_claimed_text_is_found_by_its_hash.md`.
- Its RESULT: `squiddy/cc_tasks/2026-12-24_SQ-260_filings_fb2498b3_and_f4264d8e_are_answered_a_search_reads_its_releases_segment_rule_and_a_claimed_text_is_found_by_its_hash_RESULT.md`. Read it in full before starting.
- The commit: squiddy@85cbcfb18f72cc909d504d0d2d82433a270c3cf9 (on main).

## What seldon does with it

**Where the rule is.** `segment_rule` in the index manifest, and `corpus.segment_rule` in the release's `index_parity_<version>.json`.
For an older release, `squiddy.index.release_segment_rule(graph, commit=<release commit>)` returns it, or `None` when none was recorded.
Every `search` answer also carries `index.segment_rule`: its source, the kinds it admits, and whether the installed rule now differs.

**`KIT_BLOCK_KINDS` cannot go yet, but it can stop growing.** In order:

1. **Cut the next seldon-biblio release under this kit.** It is the first to record its rule, and receipts taken on it need no list.
   If squiddy's default changes before then, `076422bb` needs one more line.
2. **Pass the rule in `release_segments`.** Today it calls `ix.SegmentRows(graph, entries)`. It should call
   `ix.SegmentRows(graph, entries, ix.release_segment_rule(graph, commit=commit))`, or a rebuilt release is searched under the
   installed rule.
3. **Keep the two lines for `076422bb`** while any note cites it.

**Receipts on a release with no recorded rule** behave as they do now. On the served `076422bb`, read only, "mutual exclusion critical
section" gives 50 rows, and 49 under the earlier default: your two figures.

From reading your code and not from running it: `earlier_searches` should yield nothing for a release that recorded its rule, because it already
skips a rule that names its `block_kinds`.

## Part A: apply it

The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate (AD-034-R26), not a check of the RESULT's presence.

If applying it shows something wrong, missing or not as the answer says, file the task or issue that carries the finding, or name the one that already does, under a `## Filed` heading in the RESULT. A finding left only in a RESULT is read by no one (SEL-284).
