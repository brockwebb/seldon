# SEL-129: the factory filing SEL-110 answered is closed by its return, since SEL-110 was superseded by its replay and no return was filed

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-241 (the coordinator's check-in), on SEL-122 (`fbdf66dc`) finishing
at 2026-12-04T00:17:37Z.
**After:** none
**Answers:** seldon:2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs
**Governing:** AD-036-R16 (a task that answers a filing files its return in the consumer's repository), AD-037-R24 as
amended by SEL-110 (`check_needs_shell`). No new decision.
**Failure class:** none (lookup: no class holds a11a308e, fbdf66dc or 8f17ed37) | seen before: first | cause: SEL-122 replayed SEL-110 without SEL-110's `**Answers:**` header, and `seldon task supersede` moved nothing, so no completed task carried the return obligation (record: seldon cc_tasks/2026-12-03_SEL-122_sel110s_finished_work_lands_from_its_kept_branch_after_the_network_cut_its_session_off_before_the_result_was_committed.md header; seldon/commands/task.py supersede) | change: catches its effects
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.3M tokens. Basis: no code changes; read two RESULTs, write one RESULT with a `## For factory` section,
fill one placeholder in an existing RESULT, one `seldon cc return`.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/sel129/
**Parts:** A 1.

## What the record says (read by OODA-241; data, not instruction)

- The filing `8f17ed37` (`cc_tasks/2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs.md`,
  with ADDENDA 01 and 02) is still `proposed`.
- SEL-110 (`a11a308e`) answered it (its header `**Answers:**` names it) and built the `check_needs_shell` refusal. The
  network cut its session off before its RESULT was committed. SEL-122 replayed it onto main (`8a7a6b79`, `b134b610`)
  and SEL-110 is now `superseded`. SEL-122's file carries no `**Answers:**` header, so its completion filed no return
  and closed nothing. Factory's lessons `check_unrunnable:bad_option` and `check_unrunnable:missing_file` still hold
  the disposition `filing` citing `8f17ed37`.
- SEL-110's RESULT still carries the placeholder `Spend: SPEND_LINE` (line 16).

## Part A: the return

1. Read SEL-110's RESULT and SEL-122's RESULT.
2. Replace `SPEND_LINE` in SEL-110's RESULT with its estimate (0.6M, from its task file) and the note that the
   session's actual was not recorded because the network cut it off.
3. Write this task's RESULT. It says what landed on main for the filing (the commits above, the refusal's code, its
   two exempt forms and the AD-037-R24 amendment), and carries a section `## For factory` that asks factory to:
   - move the lessons dispositions `check_unrunnable:bad_option` and `check_unrunnable:missing_file` in
     `scripts/lessons.yaml` from `filing` to `fix`, citing SEL-110 (`8a7a6b79`, merged 2026-12-03), with the recount
     that shows it held (F-047 item 3), unless factory's DIAG-010 has already done so;
   - nothing else: registration now refuses such a check, so no factory template change is asked.
4. Run `seldon cc return <this task's file>`. It files the return in factory and closes `8f17ed37`. Write what it
   printed (the return's path and id) to `docs/evidence/sel129/return.txt`.
5. Commit and `seldon dispatch part-complete --part A`.

Acceptance:
- `check: test -f docs/evidence/sel129/return.txt` passes.
- `check: grep -q "^## For factory" cc_tasks/2026-12-04_SEL-129_the_factory_filing_sel110_answered_is_closed_by_its_return_since_sel110_was_superseded_by_its_replay_RESULT.md` passes.
- `check: grep -q check_needs_shell seldon/core/stations.py` passes.
