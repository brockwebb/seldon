# RESULT: SEL-103, seldon's event store cut-over: the command is built; the cut-over itself is the operator's to run

**Task:** `cc_tasks/2026-12-02_SEL-103_seldons_event_store_cuts_over_to_the_common_directory_and_its_ref.md` (no
addenda existed at the start). **Date:** 2026-12-02. **Branch:** `worktree-synchronous-wandering-whistle`.
**Status:** Part A built and tested (test red on main, green here; full suite run). **Parts B and C were not done, and
cannot be done by a dispatched session:** Part B needs the pass lease free and no session in flight, and this session
is that session (the dispatcher holds the lease for it), and Claude Code refuses its git in the primary checkout. Part B
also needs Part A's code on main, which happens only at this branch's merge. Part C is a reading seven days after Part B.
Both are a copy-paste recipe on the operator's desk:
`for_operator/2026-12-02_seldons_event_store_cut_over_needs_a_quiet_primary_run_these_lines.md`.

Recall used: seldon:AD-040-R5, seldon:2026-12-01_SEL-096_the_event_store_can_live_in_the_common_directory_and_be_sealed_to_its_own_ref_behind_a_switch_RESULT, seldon:AD-038-R25, seldon:AD-034-R43

How they changed the approach: AD-040-R5 is the specification of the command (seal, move, one commit naming the ref,
union line dropped; tracked code kept). SEL-096's RESULT named the API to build on (`event_ref.seal` with a
`store_path`, `project_new.refspec_step`, `store_relpath`) and its red-on-main recipe, reused here. AD-038-R25 is why
the cut-over reads kept worktrees first: SEL-096 skips the kept-events carry under `common_dir`, so lines a pre-cut-over
tree held and main lacked would never reach the store (the refusal in section 3 of the addendum). AD-034-R43 is the
store lock the cut-over holds while it moves the file, and the reason a writer that resolved the old path is a
straggler to carry, not a lost line. AD-038-R1, AD-040-R2 and SEL-092's RESULT were read and did not change the
approach beyond these.

## Part A: what was built

The record of the build is
`docs/design/AD-040_ADDENDUM_02_the_cut_over_command_what_it_refuses_and_what_a_kept_branch_meets_after_it.md`.

- `seldon events cut-over [--back] [--dry-run]` (`seldon/commands/events.py`), on `event_ref.cut_over`
  (`seldon/core/event_ref.py`). Forward: take the pass lease (not waiting); refuse a placement already `common_dir`,
  another branch than `dispatch.branch`, a dirty tree, a live per-worktree lease, or a linked worktree holding store
  lines main's store lacks; then under the tracked store's lock seal the tracked file to `refs/seldon/events` (refused
  when it is not an append to an existing ref), copy it to `<git common dir>/seldon/events.jsonl` (temp file, fsync,
  rename), set `placement: common_dir` by a text edit that keeps seldon.yaml's comments, drop the union line, remove the
  file; ONE commit naming the ref and its commit; carry any straggler; declare the fetch refspec; push the branch and
  the ref (a failed push exits 1 with the two commands that finish it). `--back`: the reverse, the ref kept.
- **Two additions beyond the task's text,** each with its ground in the addendum: (1) the straggler carry (a writer
  that resolved the tracked path before the edit re-creates the file after it; `_open_locked` opens with O_CREAT), and
  (2) the kept-worktree refusal and the report of kept branches that changed the store (section 3).
- **Found and filed:** after a cut-over, a kept branch that changed `seldon_events.jsonl` cannot be rebased onto main
  without a modify/delete conflict, and the merge round does not resolve it. 8 of seldon's 21 kept branches are such
  (`docs/evidence/sel103/kept_trees.txt`). Issue `eff501be` (merge_blocked, backlog); the cut-over names such branches
  in its output.
- `docs/evidence/sel091/data.py` now reads a cut-over repository's store where it is (`events.store_path`) and counts
  the seal's compare-and-swap retries and refusals per day from the dispatcher's logs (the pass prints them and records
  no event). Without this, Part C's re-run would have printed "not tracked here; nothing to count" for seldon. The
  baseline before the cut-over is `docs/evidence/sel103/data_before_cut_over.txt` (seldon: 8 store-related rows, the
  last 2026-12-01).

**The test that fails first,** `tests/test_sel103_cut_over.py` (9 tests): red on main `03261deb` ("No such command
'cut-over'", all 8 tests then present failing), output `docs/evidence/sel103/red_cut_over_on_main.txt`, made by
`docs/evidence/sel103/red_on_main.sh`. The scaffold test cuts over a tracked store, checks the ref holds the tracked
bytes, the common store the same bytes, one commit of exactly `.gitattributes`, `seldon_events.jsonl` and `seldon.yaml`
whose message names the ref and its commit, origin holding main and the ref; then runs two parallel tasks (both merge,
every line once, no `record:` commit after the cut-over commit, the ref holding the lines); then `--back` (the tracked
file with every line at HEAD, union line back, placement `working_tree`, ref kept, origin at the reversal commit).
The others: dry run writes nothing; refusals of a dirty tree, a held pass lease, a session in flight, a store that is
not an append to the ref, another branch, a second cut-over or `--back`, a kept worktree with unreconciled lines; the
straggler carry.

## Part B and Part C: not done here (see Status)

The recipe on the desk gives the six lines for Part B (stop file, status, dry run, cut-over with its output to
/tmp, `seldon verify`'s Event log check, stop file removed) and the two lines for Part C on or after 2026-12-09
(`data.py`, `seldon events replay-check`), with what reading reverses the decision. Part B step 2's reading is already
taken: 21 kept worktrees, 0 store lines main lacks, so no `reconcile-kept` is owed today; the command re-reads it.

## Verification

- `python -m dotenv -f .env run -- python -m pytest tests/test_sel103_cut_over.py -q -p no:cacheprovider`: 9 passed.
- Full suite on the branch (`pytest tests/ -q -p no:cacheprovider -n 6`): first run 4763 passed, 1 failed, 8 skipped in
  1368 s; the failure was `test_sel101_no_reader_outside_the_events_module_reads_the_store_path_key` (a use of
  `EVENTS_FILENAME` in `cut_over_plan`), fixed to `store_relpath`. Second run, at `9640f1ab` (after the kept-worktree
  refusal and the fix): **4765 passed, 8 skipped in 1843 s, exit 0** (log `/tmp/sel103/suite2.log`).

## Spend

196,887 tokens at `seldon dispatch part-complete --part A` (the dispatch log's count: input + cache writes + output),
of the 0.8M estimate; wall clock 4,117 s since launch, about 3,200 s of it the two full suites. Part A only is reported complete; B and C stay open on the operator's desk.
