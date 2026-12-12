# DIAG-009 evidence: `not_landed:ungated` in ai-readiness-kg, 2026-12-10 to 2026-12-12

Read 2026-12-12T22:10Z to 22:35Z. Nothing here was changed in any repository; the three tasks filed are listed in
the RESULT.

Where each line is read from:

- "ar:N" is line N of `/Users/brock/GitHub/ai-readiness-kg/seldon_events.jsonl` (the primary checkout).
- "factory:N" is line N of factory's event store (`.git/seldon/events.jsonl` under its primary checkout).
- "tick:N" is line N of factory's `state/tick_log.jsonl`.
- seldon's code is read at `05707faa`, factory's at `405c0ea0`.
- `evidence_reading.py` and its output `evidence_reading.txt` (beside this file) call seldon's own
  `evidential_check` and `gate_evidence` on each recorded finish. `silent_intervals_14d.csv` and `.json` are the
  re-run of factory's `scripts/silent_intervals.py count --days 14` at 2026-12-12T22:16Z.

## 1. The instances

The class register (`state/failure_classes.json` in factory, class `kind:merge_blocked:ungated`) holds nine
instances in nine tasks. Five are DIAG-011's (factory FAC-06 and FAC-08, 2026-11-24; critical-thinking-ai CTAI-008,
CTAI-012 and CTAI-023, 2026-11-27 and 28). Four are new, all in ai-readiness-kg:

| Task | Finish (UTC) | Store line | Stop gate | Checks in the task file | Tokens | Wall |
|---|---|---|---|---|---|---|
| AR-005 | 2026-12-10T18:59:57 | ar:51109 | pass, 0 run, 0 evidential | none | 292,360 | 4,463 s |
| AR-006 | 2026-12-11T00:11:51 | ar:51555 | pass, 0 run, 0 evidential | none | 338,499 | 4,880 s |
| AR-007 | 2026-12-11T15:43:40 | ar:51983 | pass, 0 run, 0 evidential | none | 232,485 | 4,563 s |
| AR-009 | 2026-12-11T19:25:36 | ar:52840 | pass, 3 run, 0 evidential | `grep -q`, `test -f`, `test -f` | 158,361 | 1,468 s |

Each finish records the same refusal: "no Stop gate check ran, no re-gate ran and no pass record is declared, and
the project declares no `dispatch.gate_command` to run". The four sessions spent 1,021,705 tokens and 15,374 s
(4 h 16 min) before their merges were refused.

Beside them, in the same repository on the same two days, two finishes had one evidential check each and were not
blocked `ungated`: AR-008 (ar:52395; 5 run, 1 evidential; blocked `spec_modified`, another reason) and AR-010
(ar:52826; 6 run, 1 evidential; merged on its Stop gate at 2026-12-11T18:55:13Z). AR-004 on 2026-12-03 (ar:51079;
4 run, 1 evidential) merged the same way.

## 2. The rule, and what seldon's own readers answer

- `seldon/commands/dispatch_worktree.py` lines 2475 to 2504: with no recorded evidence the merge round runs the
  project's `dispatch.gate_command`; with no gate command the task is blocked `ungated`. The key is read from the
  primary checkout's `seldon.yaml` (main), not from the branch being merged.
- `_r26_evidence` (lines 1918 to 1944): a Stop gate is evidence only when it passed and `checks_evidential > 0`.
- `evidential_check` (lines 1714 to 1754): a check is evidence only when it begins with one of the project's
  `dispatch.evidence_commands`, `pytest` by default (`seldon/core/dispatch.py` line 1090). `test`, `grep` and a
  shell are named as never evidence (line 1094).
- `evidence_reading.txt`: `gate_evidence` returns `None` for the four blocked finishes and a `stop_gate` evidence
  record for AR-008 and AR-010. Each of AR-009's three checks reads `evidential_check False`. `pytest
  tests/test_merge_gate_declared.py`, a test AR-009's session wrote and its task file did not name as a check, reads
  `True`.
- `seldon.yaml` on ai-readiness-kg's main has no `gate_command` and no `gate_record` line. On AR-009's kept branch
  (`worktree-virtual-zooming-harp`) it reads `gate_command: bash scripts/seed_worktree_from_primary.sh && make
  gate-task`.

So the four are the class's stated cause again (factory FAC-233; DIAG-011): a repository dispatching with no merge
gate, and a finish with no check that is merge evidence.

## 3. Why it came back after the cause was stated

| When (UTC) | What | Record |
|---|---|---|
| 2026-12-04 | DIAG-011 names ai-readiness-kg and arnold as still in the state; "neither is launching" | factory DIAG-011 RESULT lines 93 to 96 |
| 2026-12-04 | FAC-240's spec row `dispatcher.merge_gate_declared` reads WARNING for ai-readiness-kg | factory FAC-240 RESULT lines 46 to 50 |
| 2026-12-04 | factory files `c9b931e4` to seldon: adoption leaves the gate out and nothing says so | seldon `cc_tasks/2026-12-04_filing_from_factory_a_repository_can_be_adopted...md` |
| 2026-12-05 | SEL-152 rules it "fix, not yet filed": four-task limit, and the two repositories "are not launching" | seldon `docs/evidence/filing_rulings_2026_12_05/rulings.md` lines 270 to 287 |
| 2026-12-10T11:35:43 | factory's tick is stopped (`state/TICK_STOP`); it stays stopped until 2026-12-12T04:23:29 | tick:1741 to tick:1971 |
| 2026-12-10T17:41:03 | a Desktop thread registers AR-005 for the Friday demo, with no `check:` line | ar:51091 |
| 2026-12-10T17:45:23 | ai-readiness-kg launches it: the first launch since 2026-12-03 (`c8.stop_file_present: false`) | ar:51099 |
| 2026-12-10T18:59:57 | AR-005 blocked `ungated` | ar:51109 |
| 2026-12-10T20:37:14 | the thread registers AR-006 ("...and the work reaches main"), with no `check:` line | ar:51524 |
| 2026-12-11T00:11:51 | AR-006 blocked `ungated`. Its RESULT predicts the block and reads the rule as "no `check:` line" | ar:51555; AR-006 RESULT lines 3, 16, 51 |
| 2026-12-11T14:22:11 | the thread registers AR-007, with no `check:` line | ar:51958 |
| 2026-12-11T15:21:15 | the thread registers AR-009 on his word ("Yes, I want you to fix it"), with three checks, none evidential | ar:51972 |
| 2026-12-11T15:43:40 | AR-007 blocked `ungated` | ar:51983 |
| 2026-12-11T18:42:13 | the thread registers AR-010 with a pytest check; it merges 13 minutes later | ar:52805, ar:52826 |
| 2026-12-11T19:25:36 | AR-009, launched next by its `precedes` edge, blocked `ungated` | ar:52840 |

Nothing changed in `seldon/core/adopt.py` after 2026-12-03 (`cb916861` is its last commit). No seldon task was filed
for `c9b931e4` between 2026-12-05 and this diagnosis.

## 4. Why AR-009 cannot land by itself, and what the record tells a reader to do

- The gate that would clear the block is on the blocked branch. The round reads main's block (section 2).
- The hold rang once (ar:52876, 2026-12-11T19:41:19Z, `owner: person`): "resolve what its merge_blocked Issue names
  in the kept worktree, then `seldon dispatch redrive 75f34da7`". `seldon/core/dispatch.py` lines 2488 to 2490 give
  that remedy to every `merge_blocked`; the stored reason ("dispatcher: merge_blocked (exit 0; log ...)", ar:52841)
  does not carry the merge's reason.
- A redrive walks the task back to `accepted` and the dispatcher launches it again
  (`seldon/core/redrive.py` lines 98 to 151; AR-006's redrive at ar:51539 was followed by a fresh launch at
  ar:51545). The same task file has the same three checks and main still has no gate. seldon SEL-052's RESULT, line
  197, said the same of CTAI-008: "a plain redrive would block `ungated` again". Read from the code; not run.
- `seldon dispatch regate` takes only a task whose last finish is `stop_gate_unpassed`
  (`dispatch_worktree.py` line 4131). No command re-runs a merge round on a kept branch.
- What has landed such a branch on record: a new task with an evidential check that carries it (AR-010; CTAI-012R),
  or the repository declaring a gate (factory `d455b492`, critical-thinking-ai `a7fdf3c`).
- The refusal's words are false for AR-009: three Stop gate checks ran (ar:52837, ar:52840). The text dates from
  SEL-042, when any check counted, and was not changed when SEL-062 and SEL-076 narrowed evidence to a declared
  command.

## 5. Who could have acted on AR-009, and what each did

| Actor | What the record shows | Record |
|---|---|---|
| ai-readiness-kg's dispatcher | Rang the hold once at 19:41:19Z. No pass has taken the lease since 2026-12-11T20:01:51Z: the owner's stop file is back ("Lift this only on his word"), and every pass since ends `stopped: stop_file`. The second ring, due after 86,400 s, was not written. | ar:52876; `.seldon/lock_journal.jsonl` last line; `.seldon/dispatch_last_pass.json`; `.seldon/dispatch_held.json` (`rings: 1`) |
| factory's tick | Saw the block as new at 19:30:03Z and filed nothing: `state/TICK_STOP` was in place from 2026-12-10T11:35:43Z to 2026-12-12T04:23:29Z, the whole span of the four blocks. | tick:1887; tick:1741 to tick:1971; factory handoff FCT-22 line 233 |
| factory's check-ins | After the stop was lifted, OODA-379 and OODA-380 carried eight changes each, none of them AR-009. OODA-381 (filed 07:52:21Z) carried it as item 5 with the words "replay it". Its session ended on the account's weekly limit at 08:15Z (`api_error_status: 429`, `usage_limit_reached`) with no RESULT. OODA-382 was refused `usage_limit` at 08:40:35Z ("seven_day refused until 2026-12-19T02:00:00Z"). factory launched nothing from 08:40:16Z to 22:20:02Z. | tick:1972 to tick:1982; factory:25703 to factory:25809; factory `logs/dispatch/2026-12-12_OODA-381_...log`, last record |
| the age watch | Raised the kind at 09:08:24Z, at 13.71 h, and filed this diagnosis in seldon because factory's queue had not moved. seldon launched nothing either from 08:00Z until it launched this task at 22:14:49Z, 13.1 h later. | tick:1983; this task's file; seldon's event store line 24428 |
| a Desktop thread | Ended AR-005's episode by filing AR-006, and landed the stack by filing AR-010. None filed a landing for AR-009. | `silent_intervals_14d.csv`, rows with reason `ungated` |

The words the check-in was given are `scripts/coordinator_tick.py` line 866 in factory: every merge reason but a red
gate is worded "replay it (CLAUDE.md, the coordinator, section 3)". FAC-240 set `replay_reasons: []`
(`scripts/coordinator_tick.yaml` lines 329 to 334) because a replay "would block `ungated` itself", and factory's
CLAUDE.md lines 325 to 328 say what clears it is the gate in that repository.

## 6. Is / is not

| | Is | Is not |
|---|---|---|
| Where | A repository whose main declares no `gate_command` and no `gate_record`: ai-readiness-kg, 4 of 4; with DIAG-011's five, 9 of 9 | Any repository with either key. DIAG-011 counted 62 zero-check finishes there, none `ungated`; none since |
| Which task | One whose Stop gate passed no evidential check: no `check:` line (AR-005, AR-006, AR-007) or only `test -f` and `grep` (AR-009) | One with a pytest check, in the same repository on the same days: AR-008 was not `ungated`, AR-010 merged, AR-004 merged |
| When | From the first launch after the stop was lifted (2026-12-10T17:45Z) to the last launch before it was put back (2026-12-11T19:00Z) | While the repository was stopped (2026-12-03 to 2026-12-10): the state stood and nothing was blocked |
| Who wrote the task | A Desktop thread, four times in 22 hours, under a demo deadline | The same thread's AR-008 and AR-010, which carry a pytest check. AR-008 was registered 11 minutes before AR-009 (ar:51968, ar:51972), so a pytest check was known to the author and was not known to be what the merge needs |
| What ended an episode | A task with an evidential check that carried the branch (AR-010, filed by a Desktop thread; 23.9 h for AR-005) | By itself: never, in any of the nine. A redrive: never tried on an `ungated` block, and by the code it cannot |
| What nothing acted on | AR-009: its repository stopped by its owner, the tick stopped, the one check-in that carried it ended by the account's limit | A block in a repository whose dispatcher and tick both run: CTAI-012's replay was filed in 28 s (DIAG-011) |
| What was said before the session ran | Nothing: registration and launch recorded no word about the gate (AR-009's launch, ar:52832: `criteria` c1 to c12 each `ok`, none about a gate) | `seldon go`, which prints "no gate command" as a description, and factory's spec row, which nothing reads at a launch |
