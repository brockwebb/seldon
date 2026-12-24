# SEL-286: the new rule over every kept dispatch log

`replay.py` classifies each kept session with `interruption.classify` as it was at `aab37aa6` and as it is now. Run
2026-12-23 in 47 s over the eight repositories that hold dispatch logs (aacps-ai-policy, ai-readiness-kg,
critical-thinking-ai, factory, hazbrief-mcp, icsp_notebook, seldon, squiddy).

**One finish changes class: CTAI-134.** That is what the task expected.

- 3,238 session logs, 2,569 complete sessions. The 72 that did not exit 0, or that hold the CLI's
  `authentication_failed` mark, were read by both versions. The new code can only act on a stream with that mark.
- The count is one with the host's real power log, and also one when every host is assumed to have slept, no RESULT
  committed and nothing stopped. So the power log's short reach (it starts 2026-12-16) hides nothing.
- Not read: a log segment with no `EXIT=` line, which never reached a finish that reads its exit. A text search of all
  4,411 files under `logs/dispatch`, gate logs included, found the mark in the seven files below and in no other.

## The seven sessions that hold the mark

The filing found the expired-token 401 in no other log, which is right for a stream that ends on it. The mark itself is in six more:

| Session | What it shows | Class |
|---|---|---|
| critical-thinking-ai CTAI-134, 2026-12-22 | worked, slept, ends on the synthetic 401 | `session_failed` before, `interrupted` now |
| hazbrief-mcp HB-165, 2026-11-11 | worked, then "this login reached its time limit and cannot be renewed", no HTTP status | unchanged: a sign-in that was really gone |
| ai-readiness-kg AR-006, 2026-12-10 | the same words, before any model turn | unchanged |
| hazbrief-mcp HB-253, 2026-11-30 | "Not logged in", before any model turn | unchanged |
| factory OODA-378, 2026-12-10 | after network retries, a 401 on retry 9; the next turn was served 37 s later; exit 0 | unchanged |
| squiddy SQ-213, 2026-12-10 | the same, a 401 on retry 10; served 36 s later; exit 0 | unchanged |
| seldon SEL-161, 2026-12-09 | the same, a 401 on retry 7; served 52 s later; exit 0 | unchanged |

Two things follow.

- **The 401 clears by itself.** In three sessions of three where the CLI tried again after it, the next turn was served.
  Resuming CTAI-134's kind is therefore expected to work.
- **A login that is gone reads differently in the CLI's own record.** HB-165 had worked, so "it had worked" does not
  set it apart. The missing 401 status does, and the rule asks for the status.

## Output

```
3238 session logs in 8 repositories; 2569 sessions, 72 read by both versions

ai-readiness-kg 2026-12-10_AR-006_the_demo_run_stays_on_census_hosts_and_the
  launched 2026-12-10T20:42:10. exit 1: holds the mark, classed as before

critical-thinking-ai 2026-12-22_CTAI-134_a_work_two_authorities_have_not_confirme
  launched 2026-12-22T19:39:03. exit 1: differs
  [assumed asleep] before {'interrupted': False, 'evidence': [], 'undecided': None}
  [assumed asleep] after  {'interrupted': True, 'evidence': ['sign_in_refused', 'host_slept'], 'undecided': None}
  [power log] before {'interrupted': False, 'evidence': [], 'undecided': None}
  [power log] after  {'interrupted': True, 'evidence': ['sign_in_refused', 'host_slept'], 'undecided': None}

factory 2026-12-10_OODA-378_the_coordinators_check_in_found_4_change
  launched 2026-12-10T10:55:24. exit 0: holds the mark, classed as before

hazbrief-mcp 2026-11-11_HB-165_scichem_built_with_gfortran_and_run_on_its
  launched 2026-11-11T21:57:28. exit 1: holds the mark, classed as before

hazbrief-mcp 2026-11-30_HB-253_five_finished_worktrees_are_removed_and_th
  launched 2026-11-30T10:11:42. exit 1: holds the mark, classed as before

seldon 2026-12-06_SEL-161_a_seldon_release_reaches_the_other_reposi
  launched 2026-12-09T11:02:45. exit 0: holds the mark, classed as before

squiddy 2026-12-10_SQ-213_one_suite_run_makes_each_generated_schema_
  launched 2026-12-10T10:58:41. exit 0: holds the mark, classed as before

finishes whose class changes: {'assumed asleep': 1, 'power log': 1}
```
