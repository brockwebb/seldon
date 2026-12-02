# SEL-105: seldon rules on seven filings that have waited 31 to 67 hours: each gets its fix task or a recorded decline

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** factory OODA-198 (the coordinator), on seven `filing_unanswered` episodes the factory's age watch raised (factory FAC-186; AP-12 on factory's anti-patterns page: a cause found and never owned).
**Governing:** AD-036 (a filing is a report, never a candidate: R6; a return closes answered filings: R17); factory F-054 item 1 (something missing is work); factory F-030 item 4 (seldon's changes are what a project in use reports: every filing below is from factory or squiddy, both in use). The repository's own record is the prior art: each filing names the code it read.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.9M tokens. Basis: seven filings, each about 3 KB, each read against the code it names and ruled on, with at most one task file written per filing and no code changed here; OODA check-ins that read and file about eight changes are estimated at 0.2M, and reading code to rule is heavier.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** cc_tasks/, docs/evidence/sel105/

## Why

Seven filings in seldon have no answering task, from 31.5 to 67 hours after registration. The factory answers a filing
within 26.965 hours at its 80th percentile (76 self-cleared episodes). A filing nothing answers is a defect found and
owned by nobody. Each one ends with a question that is seldon's to rule on. This task makes the rulings. It fixes
nothing itself.

| Filing | id8 | Task file | What it asks |
|---|---|---|---|
| 1 | `8f17ed37` | `cc_tasks/2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs.md` | refuse at registration a `check:` whose argv still holds an unexpanded `$NAME`, or expand an allowlist |
| 2 | `3cbec494` | `cc_tasks/2026-11-29_filing_from_factory_a_task_completes_and_its_filings_close_while_its_work_is_only_on_a_kept_branch.md` | completion that requires the merged range to carry the Part's work; filings closing only after the answering branch merges |
| 3 | `dd54e2e6` | `cc_tasks/2026-11-30_filing_from_factory_finished_worktrees_hold_37_gb_while_the_disk_floor_stops_work.md` | finished worktrees left behind with no `worktree_removed` event |
| 4 | `2aa30e8a` | `cc_tasks/2026-11-30_filing_from_squiddy_a_relative_shared_ontology_source_is_resolved_agai.md` | one resolution of a relative `shared_ontology.source` in every reader |
| 5 | `56b7439a` | `cc_tasks/2026-12-01_filing_from_factory_a_spend_that_reads_as_zero_launches_with_no_ceiling.md` | a ceiling for a Spend that reads as zero, and a record of a launch with none |
| 6 | `0ce7f383` | `cc_tasks/2026-12-01_filing_from_factory_the_network_header_is_applied_nowhere.md` | whether the Network header can be enforced per session |
| 7 | `a16f4a24` | `cc_tasks/2026-12-01_filing_from_factory_a_seldon_merge_changed_how_the_opt_in_record_is_read_and_the_factory_dispatcher_refused_every_pass_for_57_minutes.md` | a reader change that silently withdrew a valid opt-in |

## Part A: a ruling on each filing

For each filing, in the order above:

1. Read the filing in full, and read the code it names on main as it is now. Search `cc_tasks/`, the decision
   register and `git log` for work since the filing that already answers it, in whole or in part (for example
   REVIEW-003 F-01 and SEL-072 on how a check is split, for filing 1; SEL-083 and any later change to `_BASELINE_RE`
   in `seldon/core/qc.py`, for filing 7; the filing `2026-12-02_filing_from_factory_a_pass_that_cannot_read_its_opt_in_refuses_the_check_in_and_deferrals_are_written_only_to_a_rotating_log.md`,
   which overlaps filing 7).
2. Rule, and record the ruling with its reason in `docs/evidence/sel105/rulings.md` (one section per filing, its id8
   in the heading):
   - **fixed already**: name the commit or task that fixed it and close the filing with `seldon task close`, its
     reason naming that commit or task;
   - **fix**: write and register the fix task in seldon's own form (`seldon task number SEL`, Parts with an
     `Acceptance:` list of `check:` lines, Spend sized from actuals), whose file names the filing's id8 and its
     task file's stem, so the filing is answered by it. A fix for a ruling question (for example filing 1's choice
     between a refusal and an allowlist, or filing 6's whether per-session rules hold under `bypassPermissions`)
     states the choice made and why;
   - **decline**: close the filing with `seldon task close`, its reason stating why, and say in the ruling what
     would reopen it.
   Filings 2 and 5 overlap the stop gate and the spend ceiling; one fix task may answer more than one filing when
   the change is one change, and then names each id8.
3. A fix task registered here is at most 1.8M tokens of Spend. Register at most four. A filing that needs a fix past
   that bound is ruled **fix, not yet filed**, with the reason, and stays open for the next check-in.

Acceptance:
- `check: test -f docs/evidence/sel105/rulings.md` passes.
- `check: grep -q 8f17ed37 docs/evidence/sel105/rulings.md` passes.
- `check: grep -q 3cbec494 docs/evidence/sel105/rulings.md` passes.
- `check: grep -q dd54e2e6 docs/evidence/sel105/rulings.md` passes.
- `check: grep -q 2aa30e8a docs/evidence/sel105/rulings.md` passes.
- `check: grep -q 56b7439a docs/evidence/sel105/rulings.md` passes.
- `check: grep -q 0ce7f383 docs/evidence/sel105/rulings.md` passes.
- `check: grep -q a16f4a24 docs/evidence/sel105/rulings.md` passes.

## What NOT to do

- Change no code in this task. A fix is its own task.
- Remove no worktree and delete nothing (filing 3): a removal is a fix task with its own guard.
- Do not answer a filing by naming it in a task that does not do its work; the age watch reads a task that names a
  filing as its answer, so a name without the work would hide the filing.
- Nothing is asked of the operator from this task; write no `for_operator` item.

RESULT's first lines: one line per filing, its id8, the ruling, and the task id or commit it points to.
