# SEL-066: seven open filings about filing, governed commits, the reconciler and the cost dashboard are answered

**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-29. **Authored by:** the factory coordinator (factory FAC-85; F-044, DN-003), as SQ-155 did for squiddy. Reports from projects in use (factory F-030 item 4).
**After:** f7334e26
**What is known before this starts (nothing re-measured by the coordinator).** Read each filing in full first:
- factory `8a575457`: `cc_tasks/2026-11-27_filing_from_factory_a_task_renumbered_at_filing_keeps_its_old_number_inside_its_own_acceptance_check.md`
- factory `7647be0f`: `cc_tasks/2026-11-28_filing_from_factory_commit_governed_cannot_commit_a_tracked_deletion.md`
- factory `687837e8`: `cc_tasks/2026-11-28_filing_from_factory_commit_governed_paths_take_no_glob_so_for_operator_done_cannot_be_left_out.md`
- factory `fe6517a8`: `cc_tasks/2026-11-29_filing_from_factory_the_protected_path_list_also_needs_bank_grants.md`
- factory `b4951088`: `cc_tasks/2026-11-28_filing_from_factory_the_reconciler_leaves_a_desktop_sessions_design_note_on_c7.md`
- factory `9ba1d312`: `cc_tasks/2026-11-28_filing_from_factory_registration_could_print_a_tasks_reference_class_beside_its_own_estimate.md`
- factory `47a3f64a`: `cc_tasks/2026-11-29_filing_from_factory_the_observability_dashboard_counts_each_turn_once_per_content_block.md` (factory OODA-061 measured it; factory `docs/evaluations/2026-11-28_cost_dashboards.md`)
**Governing:** AD-038 (registration, the governed commit, the reconciler, AD-038-R1 and R20), AD-024 (the observability dashboard), AD-036-R16/R17 (filings and returns). A fix that needs a decision none holds gets an addendum with prior art and a register record, and is not built here.
**Prior art:** from memory and UNVERIFIED unless confirmed and cited: `git rm` / `git add -A <path>` stage a tracked deletion; gitignore-style globs (`fnmatch`, `pathspec`) for path lists; reference class forecasting (Flyvbjerg 2006) for printing a class beside an estimate.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary for the agent. Zero model calls in code.
**Spend:** est. 1.0M agent tokens. Basis: SQ-155 answered six filings for 0.20M actual against 1.0M estimated; SQ-148 six for 0.51M. Reference class (`scripts/estimate.py`, 2026-11-29): build: 255 tasks, median 245k actual, 80th percentile 416k, template 550k.
**Parts:** A 0.5, B 0.5.
**Network:** none
**Exclusive:** yes (seldon's commit, registration and reconciler code is shared by every project)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: the dashboard filing is on main | check: test -f cc_tasks/2026-11-29_filing_from_factory_the_observability_dashboard_counts_each_turn_once_per_content_block.md

Glob and read every sibling `*governed_commits_the_reconciler_and_the_cost_dashboard*ADDENDUM*.md`. Consumer repositories are read by path and never written. If the session passes 0.8M with items left, finish the item in hand and list the rest first in the RESULT.

## Part A: filing, governed commits and protected paths

For `8a575457`, `7647be0f`, `687837e8` and `fe6517a8`: a red test that reproduces each one, then the fix. A path list that takes a glob keeps every exact path it takes today working.

Acceptance:
- `check: sh -c "ls cc_tasks/*governed_commits_the_reconciler_and_the_cost_dashboard*_RESULT.md"` passes.

## Part B: the reconciler, the reference class, the dashboard, and the returns

For `b4951088` and `47a3f64a`: a red test, then the fix; for the dashboard, the corrected count on one recorded turn is put in the RESULT beside the old. For `9ba1d312`: build it only if registration can read the class without a new dependency on factory's code; otherwise return it with the reason. Run the gate. Write the RESULT with `## For the consumer`, then `seldon cc return` for each filing answered.

Acceptance:
- `check: sh -c "grep -q '^## For the consumer' cc_tasks/*governed_commits_the_reconciler_and_the_cost_dashboard*_RESULT.md"` passes.
