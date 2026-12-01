# REVIEW-006: seldon's code merged from 2cf974c1 to 6b9cfda7, reviewed by a session that did not write it

**Task:** `cc_tasks/2026-12-01_REVIEW-006_review_617_changed_lines_of_seldon_code_merged_since_2cf974c1.md`
**Method:** factory DN-007 / F-048, harness FAC-63: the diff alone given to a fresh subagent with
`review_prompt_change.md` and `review_prompt_generic.md`; every finding then read against the live line by this
session. Record: `findings.yaml` beside this file. Reviewer's report, verbatim: `reviewer_part1.md`.

## Coverage

- `git merge-base --is-ancestor 6b9cfda7391e7e6a37eab62dafdaa1e5e3984bc3 main` held.
- `git diff --no-renames 2cf974c1 6b9cfda7` over the task's counted globs, less its exclusions: **617 changed lines in
  10 files**, matching the task's count: `scripts/observability_collect.py` (65), `seldon/cli.py` (157),
  `seldon/commands/cc.py` (23), `seldon/commands/dispatch.py` (33), `seldon/commands/dispatch_worktree.py` (13),
  `seldon/commands/go.py` (6), `seldon/core/dispatch.py` (123), `seldon/core/qc.py` (74), `seldon/core/returns.py`
  (121), `seldon/domain/research.yaml` (2). The range is SEL-074 (multi-filing returns, the coordinator's held ring,
  the remedy prefix), SEL-075 (the R9 ruling: parallel baseline, disk reservation) and SEL-079 (the lazy CLI, the
  observability token attribution). `docs/evidence/sel079/*.py` fall under the `docs/**` exclusion.
- Under 3,000 lines, so one group: `/tmp/wk_d6a91/change.diff` (966 lines of diff).
- One fresh general-purpose subagent, prompt in the task's order (scope paragraph naming `CLAUDE.md`, the change
  prompt with the diff path, the generic prompt verbatim). It ran the eight lenses in turn and the removed-guard
  table: 130,704 tokens, 31 tool calls, 4 min 10 s. It did not run the suite (this session did).

## Verification

Each lens finding was read against the live line in this worktree (= main at 6b9cfda7 for these files):

- **L1-1 / L4-3** (`--answers` adds a filing on a re-run): the code does what the reviewer says
  (`seldon/core/returns.py:196-199`, `:633-639`), and `docs/decisions/register/00463_seldon-ad-036-r18_amend.yaml`
  records that exact behaviour as the amended rule ("a filing named after the return was filed is closed by that
  return"). The behaviour is CONFIRMED; the asked-for refusal is declined as a new decision (F-01).
- **L5-1 / L5-2**: `close_filing`'s `rel_path` is unused (`seldon/core/returns.py:497-519`); `walk_to_completed` is
  called with no reference to the return; `answers_external` is set once at registration (`seldon/commands/cc.py:1608`).
  CONFIRMED (F-02). L5-2's string-versus-list point is documented in `seldon/domain/research.yaml:287` and is not a
  separate finding.
- **L1-2**: `grep -rn "dispatch_held\|HELD_OWNER" seldon/` finds only the writer and constants; `grep -rl dispatch_held`
  over factory's `scripts/` finds nothing (only factory docs and evidence name it). CONFIRMED (F-03).
- **L2-1**: `seldon/commands/dispatch_lane.py:101` passes `None` for `running_ids`; `seldon/commands/dispatch.py:251`
  reserves only `if running_ids is not None`. CONFIRMED (F-04).
- **L2-2**: `disk_reserved` (`seldon/core/dispatch.py:2525-2558`) reads the store alone. Whether any live path ends a
  launch without a `dispatch_finished` was not reproduced; PLAUSIBLE (F-05). Its consequence is over-reservation
  (launches wait), not two sessions sharing space.
- **L1-3**: `grep -rn PARALLEL_FIRST_MAX seldon/` finds the constant and one message string. CONFIRMED (F-06).
- **L2-3 / L7-1**: `held_remedy` (`seldon/core/dispatch.py:2108-2122`) has branches for `merge_blocked` and
  `stop_gate_unpassed` only; `seldon/commands/dispatch_worktree.py:2168` writes `"dispatcher: merged, ..."` by hand.
  CONFIRMED (F-07). The reviewer's `seldon/core/reconcile.py:442` is `message_for`, a commit subject, not a block
  reason; that site is dropped.
- **L4-1**: `pytest tests/test_sel073_part_b.py::test_part_b_every_command_the_readme_names_ships -p no:randomly
  -p no:xdist` fails on this snapshot ("commit-governed", "hooks", "dispatch", ... missing). CONFIRMED (F-08).
- **L7-2**: the added `read_events` calls are there; their cost was not measured. PLAUSIBLE (F-09).
- Lenses 3, 6 and 8 reported nothing.

## Classes

No finding is of a class this task fixes itself (`data_loss`, `unbounded_spend`, `operator_authority`):

- F-03 removes a page for one class of hold, on the operator's own words (factory
  `docs/2026-11-28_operator_dictation_an_alert_that_was_not_his.md`); it takes no authority from him and spends
  nothing. Its gap is a missing reader, queued.
- F-04 and F-05 are the c12 disk preflight's reservation: F-04 admits a lane launch against unreserved free space
  (c12's own `free >= need` still holds), F-05 over-reserves. Neither deletes or overwrites anything; REVIEW-001 and
  REVIEW-003 kept `data_loss` for direct destruction (a deleted directory, a kill of a reused process group).
- F-06's uncapped `max_parallel` needs an accepted opt-in record and is bounded by the allowance week's grant
  (factory F-045).

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | minor | CONFIRMED | other | `seldon/core/returns.py:199` | SEL-074 made `seldon cc return --answers` add to the task's Answers header instead of refusing a value that differs from it, so a re-run with `--answers <any local filing with the same consumer>` walks that filing to completed (returns.py:196-199, 633-639); a mistyped ref closes an unrelated filing. The reviewer asks for the refusal back | wont_fix: The behaviour is the accepted rule, not a defect of its code. AD-036-R18 as amended by AD-036-R36 (docs/decisions/register/00463_seldon-ad-036-r18_amend.yaml) reads "--answers is repeatable and adds to the header's filings, never replaces them, all with one consumer; a filing named after the return was filed is closed by that return", and tests/test_sel074_four_filings.py:229 pins it (hazbrief-mcp HB-249's shape). Restoring the refusal is a new decision this task may not take. The provenance gap the reviewer pairs with it (no receipt of the return on the closed filing) is F-02, queued to SEL-082, which keeps the rule and records it. |
| F-02 | major | CONFIRMED | other | `seldon/core/returns.py:497` | close_filing takes rel_path and never uses it, and walk_to_completed records no link to the return, so a filing closed by a return carries no receipt of the document that answered it. On the existing-return path a filing added by --answers is closed by a return written before it was named, whose text does not mention it, and the answering task's answers_external (cc.py:1608, set once at registration) never names it | queued: 2026-12-01_sel_082_a_filing_a_return_closes_records_that_return_and_the_readme_test_reads_the_lazy_groups_command_list |
| F-03 | major | CONFIRMED | other | `seldon/commands/dispatch.py:2238` | A coordination-lane task's held ring is recorded as dispatch_held with owner coordinator and the operator's notifier is skipped; the comment says the coordinator reads that event, but nothing in seldon/ reads dispatch_held or its owner, and grep finds no reader in factory's scripts/. A lane task blocked while its coordinator is down or stuck rings into nothing for as long as it stays blocked, with no escalation | queued: 2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk |
| F-04 | major | CONFIRMED | other | `seldon/commands/dispatch_lane.py:101` | The lane look calls evaluate_queue with running_ids None, and evaluate_queue adds the SEL-075 disk reservation only when running_ids is given (dispatch.py:251), so a lane launch is admitted by c12 against free space with no reservation for the worktree, in-place and lane launches still running; no test drives the lane look's c12 | queued: 2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk |
| F-05 | minor | PLAUSIBLE | other | `seldon/core/dispatch.py:2525` | disk_reserved counts a launch as running from the event store alone (newest dispatch_launched with no later dispatch_finished), not cross-checked with the pass's live claims and leases; a launch that ends without a dispatch_finished (dispatcher killed after the launch event, a task walked by hand) reserves its allowance on every later pass, holding parallel launches back | queued: 2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk |
| F-06 | minor | CONFIRMED | other | `seldon/core/qc.py:240` | PARALLEL_FIRST_MAX is read only by a status message (dispatch.py:2732); parallel_findings (qc.py:332) accepts any max_parallel once a repository has an opt-in record, and nothing checks that the record states the baseline AD-037-R9 as amended requires, so the first-opt-in cap of 2 exists only in prose | queued: 2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk |
| F-07 | minor | CONFIRMED | other | `seldon/core/dispatch.py:2108` | held_remedy picks its remedy by parsing free-text block reasons and has no branch for return_unfiled, whose block (dispatch_worktree.py:2168) hardcodes the "dispatcher: " prefix instead of BLOCK_REASON_PREFIX; a merged task with an unfiled return is told to `seldon dispatch redrive` when its fix is `seldon cc return`, then `seldon cc complete`. (The reviewer's second site, reconcile.py:442, is a commit message, not a block reason.) | queued: 2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk |
| F-08 | minor | CONFIRMED | other | `tests/test_sel073_part_b.py:244` | test_part_b_every_command_the_readme_names_ships asserts against set(cli.commands), which under SEL-079's LazyGroup holds only the commands already loaded; run alone (-p no:randomly -p no:xdist) it fails with six commands missing, and it passes in the suite only when an earlier test in the same worker loaded them | queued: 2026-12-01_sel_082_a_filing_a_return_closes_records_that_return_and_the_readme_test_reads_the_lazy_groups_command_list |
| F-09 | note | PLAUSIBLE | other | `seldon/core/dispatch.py:2525` | read_events(project_dir) now runs in evaluate_queue's reservation, disk_recheck and the status view, parsing the whole event store again each time in a pass; the cost grows with the store and was not measured | queued: 2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk |
<!-- findings-table:end -->

## Follow-ups

- **SEL-082** (task b0ce4240): F-02, F-08.
  `cc_tasks/2026-12-01_sel_082_a_filing_a_return_closes_records_that_return_and_the_readme_test_reads_the_lazy_groups_command_list.md`
- **SEL-083** (task 1a74cdad): F-03 to F-07, F-09.
  `cc_tasks/2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk.md`
