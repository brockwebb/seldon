# How often a merge gate started under settings main had already changed

**Read:** 2026-12-27, read only, by `docs/evidence/gate_settings_at_start/count.py`, over every repository under `~/GitHub` with a
`seldon.yaml` and an event store. Repositories with no merge gate in the window are not listed.

**The answer:** 3 of 290 merge gates since 2026-12-11 started after their project's gate settings had changed on main since the
session's launch. One of the three did not pass: ARN-008, ended by the old limit. No other was red or timed out.

- **A merge gate** is a `gate_run` at call site `merge_gate` or `regate`, or a `gate_recorded` (the record made at the merge).
- **Changed** means that `seldon.yaml` at main's head when the session was launched, read from main's reflog, differs from the file at the
  gate's `base` in `gate_command`, `gate_timeout_s`, `dispatch.gate`, `dispatch.gate_record` or `stations.interpreter`.
- **Run by a pass on kept work** is a gate after the launch's own finish. The pass had just loaded main's file, so these are counted
  as gates and not as having met the gap.
- **Limits.** `session` here is the launch; a supervisor loads its settings within seconds of it. A gate can pass under old settings that
  the new ones would have failed; the two factory gates were not run again to see.

| Repository | Merge gates since 2026-12-11 | Run by a pass on kept work | Not readable | Settings had moved | Of those, red or timed out |
|---|---|---|---|---|---|
| aacps-ai-policy | 1 | 0 | 0 | 0 | 0 |
| arnold | 21 | 3 | 0 | 1 | 1 |
| critical-thinking-ai | 61 | 5 | 0 | 0 | 0 |
| factory | 106 | 12 | 0 | 2 | 0 |
| icsp_notebook | 28 | 0 | 0 | 0 | 0 |
| seldon | 50 | 4 | 0 | 0 | 0 |
| slosh-pipe | 2 | 0 | 0 | 0 | 0 |
| squiddy | 21 | 1 | 0 | 0 | 0 |
| **all** | 290 | 25 | 0 | 3 | 1 |

| Repository | Task | Launched (UTC) | Gate started | Settings that differed | Outcome | Seconds | Event |
|---|---|---|---|---|---|---|---|
| arnold | `f6d46e19` 2026-12-24_ARN-008_every_executed_plan_turns_into_text_and_b | 2026-12-25T04:30:03 | 2026-12-25T04:49:48 | gate_timeout_s | timeout | 1800.048 | `69013238` |
| factory | `b344159a` 2026-12-25_OODA-592_the_coordinators_check_in_found_8_change | 2026-12-25T16:12:33 | 2026-12-25T16:24:35 | gate | pass | 142.427 | `2e208cc1` |
| factory | `afa0d642` 2026-12-26_FAC-668_a_wait_that_a_stop_ended_is_told_so_when_ | 2026-12-26T10:49:37 | 2026-12-26T11:16:38 | gate | pass | 58.024 | `5518a46a` |
