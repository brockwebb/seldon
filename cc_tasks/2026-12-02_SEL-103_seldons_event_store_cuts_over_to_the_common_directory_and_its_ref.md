# SEL-103: seldon's event store cuts over to the common directory and its ref

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** SEL-096's RESULT, as AD-040 section 7 plan step 2 and AD-040-R5 ask.
**After:** 2026-12-01_SEL-096_the_event_store_can_live_in_the_common_directory_and_be_sealed_to_its_own_ref_behind_a_switch
**Governing:** AD-040 (R1 to R5, section 8), AD-040 ADDENDUM 01 (what SEL-096 built and where it departs from R3's
text); AD-034-R43, R44; AD-038-R1, R25.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: SEL-096 built the mechanism; this adds one command (the cut-over), its test on a
scratch repository, the cut-over of seldon itself under the pass lease, and a week's reading of AD-040 section 8.
**Parts:** A 0.5, B 0.3, C 0.2.
**Network:** none beyond the push of main and of `refs/seldon/events` to seldon's own origin.
**Exclusive:** yes. The cut-over moves the file every session appends to; no session may be running while it moves.
**Touches:** seldon/core/event_ref.py, seldon/commands/events.py, seldon.yaml, .gitattributes, seldon_events.jsonl, tests/, docs/design/, docs/evidence/sel103/

Read first, in full: AD-040 (sections 5, 7 and 8), AD-040 ADDENDUM 01, SEL-096's RESULT and its evidence
(`docs/evidence/sel096/`).

## Part A: the cut-over command

1. `seldon events cut-over` (AD-040-R5): under the pass lease, with no dispatched session in flight and a clean tree on
   the configured branch, it (a) seals the tracked `seldon_events.jsonl`'s bytes to `refs/seldon/events`
   (`event_ref.seal` with the tracked file as its store), (b) copies the file to `<git common dir>/seldon/events.jsonl`
   byte for byte, (c) sets `event_store.placement: common_dir` in seldon.yaml, removes the file from main's tree and
   drops its `merge=union` line in ONE commit whose message names the ref and its commit, (d) declares the fetch
   refspec (`project_new.refspec_step`) and pushes main and the ref. It refuses, naming why, on anything else (a held
   lease, a session in flight, a dirty tree, a store that is not an append to an existing ref). `--dry-run` prints
   the steps. The reversal (AD-040 section 8) is `seldon events cut-over --back`: the ref's blob committed as
   `seldon_events.jsonl`, the union line restored, the placement set to `working_tree`, the ref kept.
2. A test on the dispatch scaffold: cut over, then run two parallel tasks; the store holds every line once, no
   `record:` commit is made after the cut-over commit, the ref holds the lines; then `--back` restores the tracked
   file with every line. It fails first on main (no such command); keep the red output.

## Part B: seldon cuts over

1. Run Part A's command in the primary under the pass lease (the dispatcher's stop file set while it runs), record
   its output in `docs/evidence/sel103/`, and confirm `seldon verify` passes its "Event log" check (the ref on origin).
2. Kept worktrees from before the cut-over still hold tracked store lines: run `seldon dispatch reconcile-kept` for
   each, or record why one cannot be (their branches carry the tracked file; AD-038-R25's union branch appends the
   missing lines to the new store).

## Part C: a week's reading

1. Seven days after the cut-over, re-run `docs/evidence/sel091/data.py` and count AD-040 section 8's readings for
   seldon: merge blocks, stuck entries or refusals naming the store (expected none), compare-and-swap refusals of the
   seal, `seldon events replay-check` of the ref against the graph. Record them in `docs/evidence/sel103/`.
2. If any reading shows the decision wrong, reverse (Part A's `--back`) and say so; otherwise file the consumers'
   cut-over to factory, whose filing `cc_tasks/2026-12-01_filing_from_seldon_the_event_store_cut_over_in_every_repository_after_sel096.md`
   holds the portfolio's list.

Acceptance:
- `check: python -m dotenv -f .env run -- python -m pytest tests/test_sel103_cut_over.py -q -p no:cacheprovider` passes.
- `check: sh -c "grep -q '^Recall used' cc_tasks/*SEL-103*_RESULT.md"` passes.

## What not to do

- Do not cut over any other repository: each consumer's cut-over is its own task (AD-040 section 7 step 3).
- Do not delete the tracked placement's code (AD-040-R5 keeps it until every repository has run a week clean).
- Do not move the prior-art query log or the verdict ledger (AD-040 section 6).
