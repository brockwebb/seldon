# ADDENDUM 01 to 2026-11-29_SEL-066_seven_open_filings_about_filing_governed_commits_the_reconciler_and_the_cost_dashboard_are_answered: AD-038-R49 holds the protected-path decision, so fe6517a8 is built here

**Author:** OODA knowledge source on f7334e26 (AD-038-R16)
**Date:** 2026-11-29
**Predecessor:** SEL-065 (`f7334e26`), RESULT
`cc_tasks/2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered_RESULT.md`,
which is on main at this addendum's HEAD (`seldon/core/stations.py` has `REFUSED_PREMISE_WAITING`; register records
`00433` AD-038-R48 and `00434` AD-038-R49 are numbered).

## What changed

This task was written when factory `fe6517a8` ("the protected-path list also needs `bank/grants/**`") was an add-on
to factory `12dc162d`. That filing had no ruling then, and SEL-066's governing line says a fix that needs a decision
none holds gets an addendum, not a build. SEL-065 has since ruled on it, and the return FAC-93 has closed `12dc162d`:

- **AD-038-R49** (`docs/design/AD-038_ADDENDUM_18_a_launch_premise_waits_a_sessions_own_spec_is_refused_at_the_tool_and_paths_no_branch_may_change.md`
  §3): a project may declare `dispatch.protected_paths`, a list of git `wildmatch` patterns (`*` does not cross `/`,
  `**` does). No dispatched branch may change those paths **in any lane**. The merge round refuses such a branch as
  `protected_path_written`, naming the paths, before any gate runs. One function matches the patterns for every lane.
  `seldon verify` should warn on a pattern that matches no tracked path. The lane's own `writes` keep their `fnmatch`
  reading.
- R49 was accepted and **not built**. Its addendum says a follow-up task builds it, starting from a red test of
  factory's `for_operator/done/**` case.

## How this amends Part A

1. **`fe6517a8` is built here, as R49's follow-up.** A decision now holds, so this is not a ruling-only item.
   factory's question ("could the list also hold for the coordination lane?") is answered by R49's "in any lane". A
   protected path is refused even where `dispatch.coordination_lane.writes` lists it, because R49 narrows the lane's
   `writes` and does not give way to them. Red tests first:
   - factory's `for_operator/done/**` case (named in R49), and
   - `bank/grants/**` written by a coordination-lane branch whose `writes` include `bank/grants/**`, refused as
     `protected_path_written`.
   Leave the lane `writes` on `fnmatch`, as R49 says. Do not move them in this task.
2. **`687837e8` (`commit-governed` paths take no glob):** reuse R49's one `wildmatch` matcher rather than adding a
   second glob dialect. The task's own rule still holds: every exact path the command takes today keeps working. If
   the session finds a reason the governed commit needs other semantics, record that as a decision with its prior art
   (gitignore(5), and `pathspec`'s `gitwildmatch` if a library is weighed against Section 8's lean-stack rule). Do not
   diverge silently.
3. **Returns.** The return for `fe6517a8` names R49 as the ruling and this task as its build. It says factory can
   declare `bank/grants/**` and `for_operator/done/**` once this merges, and that moving the OODA's bank writes to the
   tick is factory's call.

## Unchanged

Both premises and their outcomes, Part B, the Parts weights and the spend estimate are unchanged. **Rule numbers:**
SEL-065 took AD-038-R47 to R49 (R47 is the amendment of R27). Write any new AD-038 rules as pending records, and the
merge numbers them.
