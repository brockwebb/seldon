# RESULT: DIAG-009. The four new `ungated` blocks are the class's stated cause, in the one dispatching repository that never got the fix; and AR-009 waits because it is the task that carries that fix, cannot land without it, and every actor that could have landed it was stopped

**What keeps producing this kind.** The cause factory FAC-233 and DIAG-011 stated still holds: a repository whose
main declares no merge gate, and a finish with no check that counts as merge evidence. ai-readiness-kg was named in
that state on 2026-12-04 and left in it, because it was not launching. On 2026-12-10 its stop was lifted for the
Friday demo and it launched six tasks in 25 hours. The four whose checks were none, or only `test -f` and `grep`,
were blocked `ungated`: AR-005, AR-006, AR-007 and AR-009. The two with a pytest check were not. The four sessions
spent 1,021,705 tokens before their merges were refused.

AR-009 is the task that declares the gate. Its three checks ran and passed, none is merge evidence, and the merge
round reads the gate from main, which has none. So the fix for the block is blocked by the block. Then nothing
acted on it, for three reasons that are each a stop and not a defect: the repository's stop file was back in
place within 41 minutes; factory's tick was stopped for the whole two days (`state/TICK_STOP`, 2026-12-10T11:35Z to
2026-12-12T04:23Z); and the one check-in that carried the block (OODA-381) ended on the account's weekly limit with
no RESULT. Two texts made it worse: the dispatcher's remedy for the hold says to redrive, and the tick's line to
the check-in says "replay it". Neither can land an `ungated` block.

**What I am sure of** (each from a record, in `docs/evidence/diag009/evidence.md`). All nine instances of the class
are in a repository with no gate on main; none is in a repository with one. Each of the four new finishes has
`checks_evidential: 0`, and seldon's own `gate_evidence` returns nothing for it. AR-009's branch declares the gate
and main does not. No seldon task was filed for filing `c9b931e4` between its ruling on 2026-12-05 and today. No
episode of this kind has ever cleared by itself.

**What I am not sure of.** That a redrive of AR-009 would be blocked again: I read the code and seldon SEL-052's
RESULT, which says so of CTAI-008; I ran no redrive. What OODA-381 would have done with "replay it": its session
left no RESULT. Whether AR-011, filed here, merges on its one pytest check: AR-010 did by the same route on
2026-12-11; I launched nothing. Whether ai-readiness-kg is on the floor or put aside for good: its stop file says
"baselined and put aside", and factory's shelf in `registry.md` reads "None."; that is his to say.

**The one observation that would settle the rest.** AR-011's finish, once the stop is lifted. If it merges with
`evidence.source: stop_gate`, the gate is on main, and the next finish there with no evidential check runs
`dispatch.gate_command` in place of blocking, the cause stands and is removed in that repository. If any repository
that declares `gate_command` or `gate_record` ever records an `ungated` block, the cause is refuted.

**SFV class:** kind:merge_blocked:ungated | sfv: T4 (secondary T1)

**Failure class:** kind:merge_blocked:ungated | seen before: 11 (factory:FAC-06, factory:FAC-08, critical-thinking-ai:CTAI-008, critical-thinking-ai:CTAI-012, critical-thinking-ai:CTAI-023, factory:FAC-233, factory:FAC-240, ai-readiness-kg:AR-005, ai-readiness-kg:AR-006, ai-readiness-kg:AR-007, ai-readiness-kg:AR-009) | cause: a repository whose main declares no `dispatch.gate_command` and no `gate_record` blocks every finish that passed no check that is merge evidence; the fix was made in factory and critical-thinking-ai and deferred in ai-readiness-kg while it was not launching, seldon says nothing of the state when a task is registered or launched, and the branch that declares the gate there is itself blocked for want of it (record: seldon docs/evidence/diag009/evidence.md sections 1 to 4; seldon docs/evidence/diag009/evidence_reading.txt; ai-readiness-kg seldon_events.jsonl lines 51109, 51555, 51983 and 52840) | change: removes the cause | sfv: T4 (secondary T1)

Why T4, as I read `docs/evidence/fac247/sfv_taxonomy_as_read.md` in factory. The dispatcher's rule is deterministic
and right, so the rule is not the incident. What started each failure was a revision that did not reach every place
the old value was in use: the class was answered "each repository that had it declared a gate" while one enabled
repository had not; a ruling's reason ("not launching") stayed in force after the repository launched; FAC-240
ended the replay and the tick's line still says "replay it"; SEL-062 and SEL-076 narrowed what counts as a check
and the refusal still says "no Stop gate check ran". T1 is secondary: authors read "check" as any `check:` line
(AR-006's RESULT, AR-009's title). This coding is my reading, not a measured one.

Recall used: seldon:2026-12-09_DIAG-007_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT

That RESULT gave the form of the first lines and of the two lists, and named the filing helper
(`docs/evidence/diag005/tools/file_fix.py`), which filed all three tasks at the first try. The other seven hits were
not opened. Factory DIAG-011's RESULT, which the recall did not list, is where this diagnosis started: it is the
class's earlier diagnosis.

Evidence: `docs/evidence/diag009/evidence.md` (the instances, the rule, the dated sequence, why AR-009 cannot land
by itself, who could have acted, the is / is not table); `evidence_reading.py` and `evidence_reading.txt` (seldon's
`evidential_check` and `gate_evidence` on each recorded finish); `silent_intervals_14d.csv` and `.json` (the re-run
of factory's `scripts/silent_intervals.py count --days 14` at 2026-12-12T22:16Z). "ar:N" below is line N of
ai-readiness-kg's `seldon_events.jsonl`; "tick:N" is line N of factory's `state/tick_log.jsonl`. seldon's code was
read at `05707faa`, factory's at `405c0ea0`.

## The conditions

There is not one root cause. Condition 1 is the class's cause, unchanged. Conditions 2 and 3 are why it came back
four times after it was stated. Condition 4 is why the last one cannot land. Condition 5 is why nothing acted.

### 1. ai-readiness-kg dispatches with no merge gate (the stated cause, still true there)

- `seldon.yaml` on its main has no `gate_command` and no `gate_record` (`evidence_reading.txt`, last lines).
- The four finishes: ar:51109, ar:51555, ar:51983, ar:52840. Each: `stop_gate.verdict: pass`,
  `checks_evidential: 0`, `merge.reason: ungated`.
- The same repository, the same days: AR-008 (ar:52395) and AR-010 (ar:52826) each had one pytest check; AR-010
  merged on it.
- Where it could have been caught: on 2026-12-04, when FAC-240's spec row first read WARNING for this repository.
- **Fix, in ai-readiness-kg:** AR-009 already built it (the gate command, a seed script, a test). It needs landing:
  filed as AR-011 (below).

### 2. The fix was deferred on a reason that ended, and nothing noticed it end

- DIAG-011 (2026-12-04): "neither is launching", so it filed nothing there. SEL-152 (2026-12-05) ruled factory's
  filing `c9b931e4` "fix, not yet filed", for the four-task limit and because the two repositories "are not
  launching" (`docs/evidence/filing_rulings_2026_12_05/rulings.md` lines 270 to 287).
- ai-readiness-kg launched AR-005 at 2026-12-10T17:45:23Z (ar:51099). The ruling stayed as it was for seven days.
- factory's tick, which would have carried the first block to a check-in, had been stopped six hours earlier
  (tick:1741) and stayed stopped until all four had happened (tick:1971).
- Where it could have been caught: at that first launch. seldon held both facts (the task's checks and the
  project's `dispatch` block) and compared them only after the session had finished.
- **Fix, in seldon:** the ruled design for `c9b931e4`, with a notice when a task is registered. Filed as SEL-232.

### 3. The refusal names a rule that is no longer the rule, so each next task repeated the omission

- The refusal: "no Stop gate check ran, no re-gate ran and no pass record is declared, and the project declares no
  `dispatch.gate_command` to run" (`seldon/commands/dispatch_worktree.py` lines 2499 to 2504). It was written when
  any check counted. Since SEL-062 and SEL-076 only a check that begins with an evidence command counts
  (`evidential_check`, lines 1714 to 1754).
- AR-006's RESULT read the rule from it as "no `check:` line" (its lines 16 and 51). AR-007 was filed with none.
  AR-009 was filed to fix it, titled "a branch whose task file has no check line is still gated", with three
  checks: `grep -q`, `test -f`, `test -f`. They ran (ar:52837) and the same words were printed beside
  `checks_run: 3` (ar:52840).
- The same author had registered AR-008 with a pytest check 11 minutes before AR-009 (ar:51968, ar:51972). A check
  that counts was within reach; what was missing was the knowledge that the merge needs one.
- AR-009's session wrote `tests/test_merge_gate_declared.py`. `evidential_check` reads `pytest
  tests/test_merge_gate_declared.py` as evidence (`evidence_reading.txt`). Named as a check, it would have merged
  the branch.
- Where it could have been caught: at each registration, at zero tokens.
- **Fix, in seldon:** the refusal says how many checks ran and that none is evidence, and names the project's
  evidence commands. In SEL-232, Part B.

### 4. The branch that declares the gate cannot reach main, and the remedy printed for it repeats the block

- The round reads `dispatch.gate_command` from the primary checkout (every `load_dispatch_config` call takes the
  project directory; AR-009's branch declared the key and the refusal still says the project declares none).
- The hold's remedy (ar:52876): "resolve what its merge_blocked Issue names in the kept worktree, then `seldon
  dispatch redrive 75f34da7`" (`seldon/core/dispatch.py` lines 2488 to 2490, one remedy for every
  `merge_blocked`). A redrive launches the task again with the same checks. `seldon dispatch regate` takes only a
  `stop_gate_unpassed` finish (`dispatch_worktree.py` line 4131).
- What has landed such a branch on record: a task with an evidential check that carries it (AR-010), or a gate on
  main.
- Reading main's block is right: a branch must not supply the gate its own merge runs. I recommend no change to it.
- **Fix, in seldon:** the remedy for an `ungated` hold names what clears it. In SEL-232, Part B.

### 5. Nothing acted on AR-009: three stops, and one line that pointed the wrong way

- ai-readiness-kg's dispatcher: no pass has taken the lease since 2026-12-11T20:01:51Z
  (`.seldon/lock_journal.jsonl`); the stop file reads "Lift this only on his word". The hold rang once
  (`.seldon/dispatch_held.json`, `rings: 1`).
- factory's tick: stopped from 2026-12-10T11:35:43Z to 2026-12-12T04:23:29Z (tick:1741 to tick:1971). It saw the
  block as new at 19:30:03Z (tick:1887) and filed nothing. factory's handoff FCT-22, line 233, records the stop and
  his word of 2026-12-11 23:19 EST that a stuck task "must be detected and fixed".
- factory's check-ins: OODA-381, filed 07:52:21Z, carried the block as item 5. Its session ended at 08:15Z with
  `api_error_status: 429`, `usage_limit_reached`. OODA-382 was refused `usage_limit`. factory launched nothing from
  08:40:16Z to 22:20:02Z, and seldon nothing until this task at 22:14:49Z.
- The line OODA-381 was given: "the merge's reason: ungated; replay it (CLAUDE.md, the coordinator, section 3)"
  (factory `scripts/coordinator_tick.py` line 866). FAC-240 established that a replay cannot land this block and
  changed the configuration and CLAUDE.md; this line was left.
- The stops are his and the account's. I file nothing about them.
- **Fix, in factory:** the line for an `ungated` block is worded from what clears it. Filed as FAC-398.

## Is / is not

The full table is `docs/evidence/diag009/evidence.md` section 6. Its lines that matter:

| | Is | Is not |
|---|---|---|
| Where | a repository whose main has no `gate_command` and no `gate_record`: 9 of 9 | any repository with either |
| Which task | one whose Stop gate passed no evidential check (none written, or only `test -f` and `grep`) | one with a pytest check: AR-008 and AR-010, same repository, same days |
| When | from the stop's lift (2026-12-10T17:45Z) to its return (2026-12-11T20:02Z) | the week the repository was stopped in the same state |
| What ended an episode | a new task with a pytest check that carried the branch (AR-010, filed by a Desktop thread) | by itself, or by a redrive: never |
| What waited unseen | AR-009: repository stopped, tick stopped, the one check-in ended by the account's limit | a block where dispatcher and tick both ran (CTAI-012: replayed in 28 s) |

## What only he holds

Nothing is asked. One thing waits on him and is his by the stop file's own words: AR-011 launches only when
ai-readiness-kg's stop is lifted. If he wants the gate landed, in any shell:

1. `mv /Users/brock/GitHub/ai-readiness-kg/.seldon/DISPATCH_STOP /Users/brock/GitHub/ai-readiness-kg/.seldon/DISPATCH_STOP.held-2026-12-12`
2. Wait for the next pass (five minutes or less) and AR-011's session (about fifteen). `cd /Users/brock/GitHub/ai-readiness-kg && seldon dispatch status` shows it.
3. To put the repository aside again: `mv /Users/brock/GitHub/ai-readiness-kg/.seldon/DISPATCH_STOP.held-2026-12-12 /Users/brock/GitHub/ai-readiness-kg/.seldon/DISPATCH_STOP`

AR-011 is the only task there that can launch: the last pass listed five open tasks, each `not_a_candidate:
no_source_file`.

## Fixes already filed by others

- none

## Filed

- ai-readiness-kg: cc_tasks/2026-12-12_AR-011_ar_009_s_kept_branch_lands_on_main_so_this_repository_declares_its_mer.md
- seldon: cc_tasks/2026-12-12_SEL-232_filing_c9b931e4_is_answered_a_project_that_dispatches_with_no_merge_ga.md
- factory: cc_tasks/2026-12-12_FAC-398_the_check_in_s_line_for_an_ungated_block_says_what_clears_it_and_no_lo.md

## About the three filed

- **AR-011** (ai-readiness-kg task `9af2ec09`, est. 0.15M, `Exclusive: yes`). It cherry-picks AR-009's four commits
  and names `pytest tests/test_merge_gate_declared.py` as a check, which is merge evidence; AR-010 is its
  precedent. Registration wrote a `lands` edge to AR-009 (`75f34da7`), so it launches first. It does not close
  AR-009: a closure written from a branch that is then blocked would say work landed that did not. Its
  failure-class line says `removes the cause`, for that repository.
- **SEL-232** (seldon task `d427813d`, est. 0.8M, `Exclusive: yes`). It answers filing `c9b931e4` with SEL-152's
  ruled design, and adds three things from this diagnosis: a notice when a task with no evidential check is
  registered in a project with no gate; a refusal that says what ran; a remedy that clears the block. It refuses
  nothing (FRICTION-002 as the filing reads it; `fixing-a-fault`: a change adds a sensor by default). Its two
  published sources, RFC 9457 and Shore 2004, were not read from held copies and are marked so; its step 1 asks the
  Library.
- **FAC-398** (factory task `1c9f42ff`, est. 0.3M, `Exclusive: no`). One wording function and its test. Its
  failure-class line says `catches its effects`: it changes what a check-in is told after a block, not whether the
  block happens.
- Each draft was read by factory's `touches_lint.findings` (no finding) and `failure_classes.parse_line`, and by
  seldon's `task_parts`, `part_criteria` and `evidential_check`: every Part's section was found and each task has
  an evidential check.
- Two things the registrations printed. ai-readiness-kg's: "this registration's event lines were NOT committed
  (store_dirty_before_registration)"; its store was already modified by factory's filing of 2026-12-12T07:02Z, and
  its dispatcher commits store lines on its first pass after the stop is lifted. ai-readiness-kg's graph look
  failed (`No module named 'linkml_runtime'` under `/opt/anaconda3/bin/python`) and registration went on
  (AD-036-R47).

## Not done, and not mine to do

- No code, configuration or other task's file was changed. Nothing was launched, redriven, merged or lifted.
- AR-009 stays `blocked` and its Issue `ff4dc5ef` open until AR-011 is on main.
- arnold is in the same state (`enabled: false`, no gate). It is not dispatching; SEL-232's notices cover the day
  it is enabled.
