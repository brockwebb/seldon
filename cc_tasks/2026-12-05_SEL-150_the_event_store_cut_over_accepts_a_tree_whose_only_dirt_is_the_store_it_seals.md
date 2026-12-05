# SEL-150: the event-store cut-over accepts a tree whose only dirt is the store it seals

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-05. **Authored by:** factory OODA-297 (the coordinator), on the `filing_unanswered` episode the factory's age watch raised for filing `96ec4349` (48.4 h unanswered).
**Answers:** seldon:2026-12-03_filing_from_factory_under_a_stop_file_the_pass_dirties_the_tracked_store_and_the_cut_over_refuses_it
**Filing answered:** `96ec4349`, `cc_tasks/2026-12-03_filing_from_factory_under_a_stop_file_the_pass_dirties_the_tracked_store_and_the_cut_over_refuses_it.md`.
**Failure class:** none (the lookup of seldon/core/event_ref.py returned no class) | seen before: first | cause: `_check_ready` refuses any `git status --porcelain` line, including the tracked store that `dispatch once` appends its observed-stop line to under a stop and nothing commits while the stop stands (record: seldon/core/event_ref.py:395) | change: removes the cause | sfv: unclassed
**Governing:** AD-040-R5 and AD-040 ADDENDUM 02 section 1 (the cut-over's readiness refusals); AD-036 (a filing is answered by its task: R6, R17). The ruling on the filing's question, made by the coordinator on the record: **the cut-over accepts a tree whose only dirt is a modification of the tracked store path it seals**, because it moves that file's bytes under the store's lock and removes it in its own commit, so those lines are carried, not lost; any other dirty path, and an untracked store, are still refused. The other two options are declined: a pass that commits under a stop acts while it was told to stand still, and a documented manual commit keeps a step on every repository's coming cut-over (factory filing `000205ed`) that code can remove.
**Prior art:** write-ahead log hand-off (the log's unflushed tail belongs to the log and moves with it, as PostgreSQL's `pg_basebackup` copies the WAL segment being written rather than refusing it); the readiness check keeps its other refusals unchanged.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.3M tokens. Basis: one readiness predicate and its test in one file, a read of the seal path to confirm it takes the working-tree bytes, and the suite run once.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/event_ref.py, tests/test_cut_over_accepts_its_own_dirty_store.py

## Part A: the store's own uncommitted lines do not refuse the cut-over

1. Read `seldon/core/event_ref.py` `_check_ready` (the `status --porcelain` refusal, near line 395) and the cut-over
   path that seals the tracked store into the common directory. Confirm it reads the tracked file's bytes from the
   working tree under the store's lock, so lines not yet committed are carried. If it reads the committed blob
   instead, stop and write that in the RESULT: the ruling does not hold and the readiness check stays as it is.
2. Write the red test first, `tests/test_cut_over_accepts_its_own_dirty_store.py`, with the fixtures the existing
   cut-over tests use (find them with `grep -ln "cut_over\|cut-over" tests/`):
   - a working-tree repository whose only dirt is an appended line in the tracked store (as `dispatch once` writes
     its observed-stop line under a stop) cuts over, and the appended line is in the common directory's store;
   - a second dirty path beside it still refuses, naming that path;
   - an untracked store path (status `??`) still refuses.
   Run it red on this code.
3. Change `_check_ready` to drop from `dirty` exactly one line: a modification (porcelain status ` M` or `M `) of the
   configured store path (`EV.store_relpath`). Leave every other refusal as it is.
4. Run the new test and the existing cut-over tests green, then the full suite.
5. The RESULT carries a section `## For factory` that says the cut-over now accepts a tree whose only dirt is its
   own store, so factory's quiet-window job (`scripts/quiet_window.yaml` `sel103-part-b`) may drop its commit of
   `seldon_events.jsonl` before the cut-over; or, if step 1 stopped, that the commit before the cut-over stays the
   documented step.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_cut_over_accepts_its_own_dirty_store.py -q -p no:cacheprovider` passes.

## What NOT to do

- Do not make `dispatch once` commit anything while a stop file stands.
- Do not accept any other dirty path, an untracked store, or a store path other than the configured one.
- Do not cut over any repository; this task changes the readiness check only.
- Edit no file in another repository.
