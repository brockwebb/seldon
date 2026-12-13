# RESULT: SEL-241. A candidate held only by an unfinished predecessor now prints its line in the pass, naming that predecessor and its state. It stays counted as a candidate.

**Task:** `2a9581dc`, `cc_tasks/2026-12-13_SEL-241_filing_47ed7cac_is_answered_a_candidate_held_only_by_an_unfinished_pre.md`.
No addenda.
**Answers:** seldon:47ed7cac (factory DIAG-020 condition 3).
**Date:** 2026-12-13. **Branch:** `worktree-eager-inventing-breeze`. Commits: `80a26480` (the test, red on main, and
the evidence), `a05c101e` (the change), `33b4a543` (the addendum and its register record). This RESULT is its own
commit.
**Ruling:** DN-006-A09-R1 in `docs/design/DN-006_ADDENDUM_09_a_candidate_held_by_its_predecessor_is_named.md`. DN-006
is ai-readiness-kg's note; its addenda 01 to 08 are in that repository, so this one is 09. The ruling is accepted with
`--decided-by cc:2a9581dc` and sits under `docs/decisions/register/pending/`. `seldon decision check` prints
`register: clean`. The merge's register commit renders it into `docs/decisions/REGISTER.md`, which is why the branch
does not edit that file.
Document line: none, seldon's design addendum is the document

Recall used: seldon:2026-10-26_SEL-011_registration_refuses_what_dispatch_would_refuse_and_every_non_candidate_gets_a_reason_RESULT, seldon:AD-034-R48

(SEL-011's RESULT lists c2 among the "dispatch-only (live state)" checks that are kept out of candidacy. That is the
first reason for keeping the candidate counted. AD-034-R48 is why a `writes` predecessor is never named; test (c)
covers it.)

**Failure class:** none (no class holds idle_slot:unnamed) | seen before: first (`failure_classes.py lookup idle_slot:unnamed --repo seldon`, 2026-12-13T06:35Z: no class; the filing counts 43 passes in 14 days to 2026-12-09) | cause: `first_refusal_reason` had no branch for c2, so a candidate whose only unmet criterion was an unsatisfied predecessor returned no reason. `_refusal_lines` printed no line for it, and `_record_last_pass` left it out of `refused`, while the pass's count of candidates included it. Found as stated (seldon/core/dispatch.py `first_refusal_reason` at `6fd998f0`, with branches for c8, c12, c7, c16, c4, c5, c10, c11, c13, c15, c17, c18, c20 and c19, and none for c2). It still held after the filing's date: 113 passes from 2026-12-11T23:52Z to 2026-12-12T23:40Z (docs/evidence/c2_refusal_line/before.md) | change: removes the cause | sfv: none (a deterministic rule in the dispatcher's code)

## Which answer, and why

The filing offered two answers: print the line, or stop counting the task as a candidate. **This task prints the
line.** That was the recommendation, and the task follows it without departure. The addendum gives the reasons in
full:

1. Candidacy is the task file's static fitness. Registration checks it with the same function (AD-038-R12), and
   SEL-011's RESULT keeps c2 out of candidacy as "live state". If c2 moved into candidacy, a task's
   `not_a_candidate` reason would change from pass to pass with another task's state.
2. Removing the task from the count would make "0 candidate(s)" true, but it still would not say who holds the task.
   That is the SEL-011 defect one level down. Slurm counts a dependency-held job as pending and gives the reason
   `(Dependency)`; it does not hide the job.
3. c2 already recorded the id and state. Only the line was missing.

## Part A

1. **Read.** The filing; DN-006 decision 2 (c2) and decision 7 (ai-readiness-kg's note); `c2_criterion`,
   `first_refusal_reason`, `_refusal_lines`, and the two other callers: `_record_last_pass`, which writes `refused`
   and `lines` into `.seldon/dispatch_last_pass.json` and is what `seldon go` renders, and `_stuck_refusals`, the
   `dispatch_stuck` streak and `status`. Also `tests/test_sel022_standing_pre_lease_refusals.py` and SEL-011's RESULT.
   `docs/evidence/c2_refusal_line/before.md` has the pass-log count:
   - The log is rotated and starts at 2026-12-10T04:49:18Z, so the filing's own window is no longer in it.
   - 168 passes since then printed `nothing launched` with at least one candidate. 113 named no candidate, and 10
     named some but not all.
   - Every unnamed candidate is accounted for by c2 alone, using the graph's `precedes` edges and the event store:
     - SEL-229, behind SEL-223, which was `blocked` from 2026-12-10T11:34:59Z to 2026-12-12T23:47:48Z, then behind
       SEL-223R while it ran.
     - SEL-230, behind SEL-229.
     - SEL-232, behind DIAG-009 while it ran.
   - The filing's finding is confirmed, and it continued after its date.
2. **Decision.** DN-006 ADDENDUM 09, ruling DN-006-A09-R1, with its record pending for the register. The order departs
   from DN-006 decision 2's table, with a reason:
   - c2 is checked after the task's own defects (c4, c5, c10, c11, c13, c15), so one of those is fixed while the task
     waits. If the wait came first, it would hide an `above_band` and that refusal's stuck streak.
   - c2 is checked before c17 (the same kind of wait on another graph) and c18 (the OODA that runs on a predecessor
     once it has finished).
3. **Failing test first.** `tests/test_a_candidate_held_by_its_predecessor_is_named.py` has 7 tests: (a), (b), (c),
   and four more covering the unchanged vector, a `writes` edge beside a waited one, the order against c17/c18, and
   the stuck streak plus last-pass record. On main's code 4 fail and 3 pass. The 3 passes are (b), (c) and "vector
   unchanged", which state behaviour main already has. The failures are pasted in `docs/evidence/c2_refusal_line/red.txt`.
4. **Change** (`a05c101e`):
   - `first_refusal_reason` returns `predecessor_unfinished` for a failed c2, in the place given above.
     `REFUSAL_REASONS` declares the new reason.
   - `evaluate` puts `predecessors_unfinished: [{id, code, state}]` on the row only when c2 fails. The list is built
     from c2's own `unsatisfied` list, so a `writes` edge is never in it. `code` is taken from the predecessor's file
     stem with `recall.task_code`.
   - c2's recorded value is unchanged, so `test_dispatch`'s c2 assertions and the serial transcript fixture stand.
   - `_refusal_lines` prints `  <id> predecessor_unfinished: c2  <file>`, then one line per predecessor:
     `      waits on 5e1630aa SEL-163 (blocked)`.
   - `_stuck_refusals` leaves the new reason out, as it already does for `recurring_class_hold`. A successor behind
     its predecessor is waiting by design, and the line names the predecessor whose state matters. Without this, one
     blocked predecessor would raise a `dispatch_stuck` and a notification for every successor behind it.
5. This RESULT.

## Checks

- `/opt/anaconda3/bin/python -m pytest tests/test_a_candidate_held_by_its_predecessor_is_named.py tests/test_sel022_standing_pre_lease_refusals.py tests/test_sel011_registration_refuses_what_dispatch_would_refuse.py -q`:
  **33 passed**.
- `test -s docs/evidence/c2_refusal_line/before.md`: passes.
- Neighbouring tests, run on the committed change, all passed:
  - `test_dispatch.py`, `test_sel097_writes_edge_dispatch.py` and `test_sel097_precedes_kind.py` (in the first run).
  - `test_dispatch_stuck_and_journal.py`, `test_sel008_*`, `test_sel010r2_*`, `test_sel014r_*` (both),
    `test_a_recurring_class_holds_*`, `test_a_task_runs_on_a_release_*`, `test_dispatch_parallel_held.py` and
    `test_after_header.py`: 192 passed.
  - The first run, before the commit, had one failure: `test_a_project_with_no_dispatch_block_is_left_alone` asserts
    `'committed' not in` output, and the version string read "uncommitted changes under seldon/". It passed once the
    change was committed.

## Observations, not built

- c1, c3 and c6 have no branch in `first_refusal_reason` either. None of them held a candidate in the evidence window,
  so they were left unchanged (the addendum's "What this does not change").
- Factory's second observation was that while an exclusive task runs in place, the last-pass record stays at the pass
  before the launch. It asked nothing, and this task does not address it.

## For factory

**Title:** factory's tick reads seldon's `predecessor_unfinished` refusal as a named holder, not an idle slot
**Spend:** est. 0.3M tokens
**Network:** none

This answers filing `47ed7cac` (DIAG-020 condition 3). Seldon now gives a candidate held only by an unfinished
`precedes` predecessor its own refusal, `predecessor_unfinished`, and keeps it counted among the candidates. It is
named in three places:

- the pass's log, as `  <id8> predecessor_unfinished: c2  <file>` followed by one `      waits on <pred id8> [<CODE>]
  (<state>)` line for each predecessor it waits on;
- `.seldon/dispatch_last_pass.json`, in `refused` (`{"task_id", "criterion": "predecessor_unfinished", "failed",
  "source_file"}`) and in the same `lines`;
- `seldon go`'s Dispatcher section, which renders those lines.

A `writes` edge is never named (AD-034-R48). The refusal raises no `dispatch_stuck`. The ruling is DN-006-A09-R1,
in seldon `docs/design/DN-006_ADDENDUM_09_a_candidate_held_by_its_predecessor_is_named.md`.

Steps:

1. Run `python -m seldon release status` and confirm that factory's link to seldon is at or after the commit that
   merged SEL-241. Until it is, factory's pass prints nothing new; stop here and wait for the link to catch up.
2. In the tick's age watch, which raises `idle_slot:unnamed`: treat a pass whose `refused` list has a
   `predecessor_unfinished` entry for each counted candidate as a pass with a named holder. Name the predecessor from
   the entry's `waits on` line, and raise no `idle_slot:unnamed` for that pass.
3. DIAG-020's Part B fix reads the predecessor from the event store, which works around the gap. Once step 2 reads the
   pass, decide in that task's OODA whether to keep the event-store reading as a second source or retire it. Record
   the decision with its reason.
4. Test this against the seldon passes of 2026-12-12 in `docs/evidence/c2_refusal_line/before.md` (SEL-229 behind
   SEL-223, `blocked`). After the link is updated, a pass in that shape must name SEL-223 and raise no
   `idle_slot:unnamed`.
