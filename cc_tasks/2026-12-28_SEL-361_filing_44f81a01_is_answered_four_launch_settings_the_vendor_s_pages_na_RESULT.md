# RESULT: SEL-361, a launch no longer lets the CLI replace a model the account is refused

**Date:** 2026-12-29. **Outcome:** done, Parts A and B.

| Setting | Outcome | Why |
|---|---|---|
| The Stop hook's cap | Left alone | A capped ending is already not merged as it stands |
| The account fallback | **Set** (switched off) | The receipt caught a swap only after the other model had done the work |
| A prompt nobody answers | Covered, and now also **set** | No kept log shows a session that asked or waited; the flag says so outright |
| Fast mode | Left alone | A `-p` session ignores a saved setting; it needs its own `--settings`, which seldon never gives |

**Four sessions ended at the cap, of 2,838 with a Stop gate.** Two never merged. Two merged later (seldon PA-002, factory
DIAG-028), each only after the check that had failed was run again and passed. None was let through.

**Not shown:** the fallback switch working. A model id that does not exist fails with a 404 with the switch and without it, so
those two calls do not tell them apart. Showing it needs a real model this account is refused. The switch rests on the vendor's page.

Recall used: seldon:AD-035-R6, seldon:LESSON-003

**Failure class:** none (settings to check; no failure from them is on record)

## What changed

- **The switch** is in `launch_spec`'s environment and laid over any inherited value. The probes that write the model lock carry it
  too: they drop every `CLAUDE_CODE_*` name, so another model could have been written into the lock.
- **When the account lacks its model,** the session exits 1 having done nothing. The task is blocked `session_failed:
  model_unavailable: the vendor refused <model> (404); no other model was used`. The notification says the same. It waits for a person.
- **`--permission-prompts none`** is on the dispatcher's command line. The permission mode is unchanged.
- **The decision:** AD-035 ADDENDUM 05 amends R6, with its register record.

## Who takes these settings

| Launch | Fallback off | `--permission-prompts none` |
|---|---|---|
| A task's session, serial or parallel | yes | yes |
| The OODA session (`dispatch_ooda.py`) | yes | yes |
| The paper audit (`audit_dispatch.py`) | yes | no: one `--print` call with no host to ask |
| The lock's probes (`models.py`) | yes | no: no tools |
| `seldon models resolve --json` | prints it | launches nothing |
| Squiddy, arnold, ai-readiness-kg and hazbrief callers | yes, they lay `launch_spec`'s `env` over the child's | their own command lines |

The last row is from reading the line in each that applies `env`, not from running them.

## Telling a capped ending from the gate's own

The gate's own ends on verdict `no_progress`, a capped one on `block`. A kill or a lost network after a refusal also leaves `block`,
so the store alone cannot name the cap. The session's log can: the CLI writes a `stop-hook-block-cap` notification, in all four
logs and no other. Details: `docs/evidence/launch_settings/readings.md`.

## Tests

- `tests/test_a_launch_names_the_four_settings.py`: 9 tests. 7 failed before the change; 2 hold what must not change.
- `tests/test_models.py` passes with it, as do 25 other files on the dispatcher's launch and finish.
- The serial transcript was re-recorded: it equals the old one once the new flag's six occurrences are removed.
- The whole suite was not run; the merge gate selects for this change.

**Files outside Touches:** `seldon/commands/dispatch_worktree.py` (the finish names the refused model), `tests/test_models.py`,
`tests/test_dispatch.py`, `tests/test_dispatch_serial_transcript.py` and its fixture. `seldon/core/dispatch.py` needed no change.

**The number to watch:** `dispatch_finished` records whose `model_receipt` has `refused`. Each is a model this account lost.

## For factory

**Nothing to build:** the four settings of your filing are answered in the table above. In a repository, the two that are set take
effect once its pass runs a seldon release that holds SEL-361. From then a refused model stops the task and names the model.
