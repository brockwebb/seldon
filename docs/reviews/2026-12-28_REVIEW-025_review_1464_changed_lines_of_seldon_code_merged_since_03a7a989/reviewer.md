# Review of the span ending at 68c670df (diff `/tmp/seldon_span_r10/change.diff`)

## What was run

As instructed, I did not run the suite or lint. All code ran through `review_run.py` in `/tmp/seldon_span_r10/w1`, with small made-up inputs. I used no database, no dispatcher command and no subagents. A case that worked shows only that case.

**Imports.** Each of these was imported alone in a fresh process and loaded:
- `commands.dispatch`, `dispatch_worktree`, `gate`, `release`, `verify`
- `core.artifacts`, `controls`, `dispatch`, `event_ref`, `events`, `gate_budget`, `gate_plan`, `interruption`, `portfolio`, `redrive`, `returns`
- `mcp_server`. It fails from the tree root in this sandbox because `.env` links outside the tree; it loads from the work folder.

| Called | Came back |
|---|---|
| `controls._signal_reach`, `_command_reach` | `--rcfile`, `--init-file` and `--emulate` are now read. `link/../secr*` through a real link is caught. The one-dash forms `-rcfile` and `-init-file` pass (L3-1). |
| `redrive.kept_route`, `route_of`, `awaiting_merge` | The moved-main, fresh, conflict, no-tier, branch-red and main-red cases route as documented. Faults: L1-1, L2-1. |
| `dispatch_worktree.merge_redriven`, with `_merge`, `_reopen` and the state read stubbed | Called `_merge` although a hold had been recorded after the redrive (L1-1). |
| `interruption.resume_plan`, `not_resumed`, `resume_clause` | Correct on my cases. |
| `gate_plan.r42_due`, `files_passed`, `repairs`, `repair_landed` | The repair case is due and names its red. A git error is taken as "not an ancestor" (L2-2). |
| `gate_budget.apply` | A 900 s recent red is left out of a 1,000 s budget that holds a 500 s changed test, and is named in `always_left_out`. |
| `events.cut_over_commit`, `_history_elsewhere`, `event_ref._back_ignored` | A quoting commit is ignored and the real one found. A failing `git show` returns None (L2-3). |
| `dispatch.concurrency_waits`, `waits_since`, `wait_line`, `_serial_waits`, `_stuck_refusals`, `merge_event_of`, `portfolio.last_pass_reading` | Correct on my cases. |
| `load_dispatch_config` | Accepts `in_place_claim`; refuses `no_header` and `model_not_in_lock` (L8-1). |
| `release._arrived`, with `holds` stubbed | A pass's promotion counts. A by-hand promotion or rollback that lacks the commit does not. |
| `returns.plan_carry`, `settle_carry`, `section_refusal`, `answers_nothing`, with graph reads stubbed | Correct on my cases. |
| `verify.check_file_hashes`, with a fake driver | Names a command per kind; only the paper section is offered to `--fix`. |

**Reviewed by reading only**, because they need Neo4j, a live pass or a launch:
- `transition_task`'s carry write, `redrive`'s write path and `regate_main_red`
- the launch paths, `_unjudged_claim`, `_record_waits` and `file_return_at_merge`
- the MCP functions and the `gate` print

## What the removed or changed guards protected

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| `_MERGED_OUTCOMES` allow-list | Which finishes count as merged | `stations.finish_landed`, called in `merge_event_of` (`seldon/commands/dispatch.py:374`). It is wider on purpose: `return_unfiled` counts. |
| Redrive always moved `blocked` to `accepted` | A hold set afterwards kept the task from launching | **Nothing**, on the merge route (L1-1) |
| Resume only after `interrupted` | No resume into an unsuitable tree | Outcome list, redrive, relaunch and fresh checks in `resume_plan`; tree and branch in `kept_tree` |
| R42 needed a green main | No re-gate while main is red | `repairs` (`seldon/core/gate_plan.py:872`), one record per task, and a gate the round must run itself (`seldon/commands/dispatch_worktree.py:2983`) |
| "Recorded no base" returned not due | No re-gate without a base | The same condition, now a permanent refusal (L2-2) |
| `last_failed` and `failed_within_wf` ran whatever they cost | A recent red was always re-run | First in the budget (`seldon/core/gate_budget.py:413`); a file left out is listed. Deliberate (SEL-337). |
| Early return when a task has no `Answers` header | No graph read for such tasks | Replaced by header plus record, `answers_nothing` (`dispatch_worktree.py:3844`) |
| Any promotion after the merge counted as arrival | none: this was too loose | Tightened by `by_pass` (`seldon/commands/release.py:388`) |
| Any commit quoting the cut-over subject counted | none: this was too loose | Subject plus placement change, `cut_over_commit` (`seldon/core/events.py:245`) |
| Missing files marked fixable in `verify` | none: the fix never worked | `fixable=bool(fix_files)` (`seldon/commands/verify.py:1038`) |

## Lens 1: scope and invariants

**L1-1**
- Severity: major
- Location: `seldon/core/redrive.py:235`, `seldon/commands/dispatch_worktree.py:5350`
- Evidence: `awaiting_merge` reads only `dispatch_redrive` and `dispatch_finished` events, and `merge_redriven` then checks only that the state is `blocked`. I gave it a merge-route redrive followed by a block reason of "operator: hold, do not merge":
  ```
  redriven: T1 blocked main_kept_moving; ... merging worktree-k (AD-034 ADDENDUM 64)
  _merge CALLED for T1
  ```
  `awaiting_merge` also stays true after `blocked -> accepted -> blocked` by hand. `seldon task update --state blocked --reason` on a blocked task replaces the reason and nothing else (`seldon/commands/task.py:415-445`).
- Why it matters: AD-038-R55 says a hold is lifted only by a hand. Here a person who changes their mind before the next pass is ignored and the branch lands on main. Before this change the redriven task was `accepted`, so blocking it stopped it. What does stop the merge now is withdrawing the task, `--fresh`, or filing an addendum.
- Fix: In `awaiting_merge`, treat a redrive as replaced when a later event moves the task into `blocked` or changes its `block_reason`. Have `merge_redriven` say why it did not merge. Test both forms of hold.

The other invariants this span states have an enforcing line, given in the table above or here:
- One R42 re-gate per task: `r42_due`'s check for an earlier `EVENT_MAIN_RED_REGATED`.
- A wait writes no event: `_record_waits` (`seldon/commands/dispatch.py:3562`) writes only the last-pass file.
- The return writer owns `Kind`: `OWNED_HEADERS` (`seldon/core/returns.py:145`).

## Lens 2: correctness

**L2-1**
- Severity: minor
- Location: `seldon/core/redrive.py:149` and `:218`, against `seldon/core/interruption.py:375-391`
- Evidence: For a merge block, a session redrive, then a relaunch that ended `launch_failed`:
  ```
  kept_route  -> None
  --regate    -> REFUSED: ... this one's last finish is launch_failed
  --fresh     -> REFUSED: ... this one's last finish is launch_failed
  resume_plan -> ('merge_blocked', '.claude/worktrees/k')
  ```
- Why it matters: Two functions disagree on which finish is current. The launch resumes the kept tree, but the person cannot ask for a fresh start or a re-gate, and `redriven_line` does not say the session resumes there. The same reading applies after a `usage_limit` finish.
- Fix: Have `kept_route` and `route_of` take the finish from `_redriven_finish`'s pass-over rule, moved into one shared function.

**L2-2**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:5259`, `seldon/core/gate_plan.py:930`
- Evidence: `is_ancestor` is `returncode == 0`. Git answers 1 for "no" and 128 for an error. With a revision git could not read (exit 128), `r42_due` returned `refused: base_not_on_main`.
- Why it matters: `regate_main_red` writes that refusal once, and the record then counts as the task's single R42 re-gate. One failed git read ends the automatic re-gate for good, with a reason that is false. Before this change the block just waited for the next pass.
- Fix: Raise when the exit code is neither 0 nor 1. `_main_red_regate` already reports an exception and retries on the next pass.

**L2-3**
- Severity: minor
- Location: `seldon/core/events.py:259-262`
- Evidence: `loaded = yaml.safe_load(text) if code == 0 else None`. With `git show` returning 128 for the real cut-over commit, `cut_over_commit` returned None, the same as "no cut-over".
- Why it matters: `_history_elsewhere` promises to raise when the answer is unknown, because "a guess either way could fork the log". For a store that was never tracked, this commit is the only trace, so an unreadable object lets a new empty store be created.
- Fix: For the commit itself, raise `EventStoreConfigError` on a non-zero `git show`, unless `git cat-file -e <rev>` succeeds and only the path is absent. Keep "absent" for a missing parent.

## Lens 3: security and egress

**L3-1**
- Severity: major
- Location: `seldon/core/controls.py:1396-1397`, `:1518`
- Evidence: SEL-341 reads `--rcfile` and `--init-file` only with two dashes. This machine's `/bin/bash` and `/bin/sh` also accept one dash; both ran `-rcfile /dev/null -c 'echo RAN'` and printed `RAN`. The guard returned:
  ```
  bash --rcfile /dev/null -c 'pkill claude'         -> refused
  bash -rcfile /dev/null -c 'pkill claude'          -> None
  bash -rcfile /dev/null <<< 'pkill -f pytest'      -> None
  bash -init-file /dev/null <<< 'pkill -f pytest'   -> None
  echo 'pkill -f pytest' | sh -init-file /dev/null  -> None
  ```
  With `-c`, the pattern `-[a-zA-Z]*c[a-zA-Z]*` matches the `c` in `-rcfile`, so `/dev/null` is taken as the script. `KNOWN_GAP_SPELLINGS` does not list this form.
- Why it matters: The guard exists because a pattern kill has hit unrelated processes on this machine. The span closed one spelling and left its twin open.
- Fix: For `bash` and `sh`, match the shell's long option names with one dash or two before reading a word as letters, both in `_first_operand` and in the search for `-c`. Add the four commands above to `tests/test_sel341_three_places_a_reading_stops_short.py`.

I found no new network call, secret read or dependency in the diff.

## Lens 4: tests

Test files exist for each change from SEL-336 to SEL-344. I read their names and searched them, but did not run them.

**L4-1**
- Severity: minor
- Location: `tests/test_a_redriven_merge_block_goes_on_from_its_kept_branch.py:305`, `:370`, `:378`; `tests/test_a_branch_that_repairs_main_is_regated_without_a_green_main.py`
- Evidence: Between a redrive and the next pass, the redrive tests cover an addendum and a fresh start, but not a hold. The flag test at `:378` covers a task whose merge was never blocked, not one with `launch_failed` after the block. A search of the repair tests for exit code 128 found nothing.
- Why it matters: L1-1, L2-1 and L2-2 each sit in one of these gaps.
- Fix: Add the tests listed in the synthesis.

## Lens 5: provenance and evidence

No finding. Each new automatic act I read leaves a record that names what it answers: `dispatch_redrive.route`, `redriven_merge`, `main_red_regate.repairs`, `not_resumed` and `refused`. `files_passed` checks the record's sha256 before trusting it.

## Lens 6: adopter readiness

No finding from this change. It does not touch `README.md`, and I did not try the install.

## Lens 7: brittleness

**L7-1**
- Severity: note
- Location: `seldon/core/controls.py:854`, `:1384`
- Evidence: This span adds two more shell spellings (SEL-336, SEL-341), and L3-1 is the next one. The code marks the path guard as a `KLUDGE` and names PL-018 as its replacement.
- Why it matters: The root cause is a text parser standing in for control at the point of action. Each review finds another spelling. The known pattern is complete mediation (Saltzer and Schroeder 1975).
- Fix: Schedule PL-018's sandboxed pilot. For signals, the profile that `review_run.py` uses here already shows the form: `(deny signal)` with `(allow signal (target same-sandbox))`.

## Lens 8: configuration keys

**L8-1**
- Severity: minor
- Location: `seldon/core/dispatch.py:1519`, `seldon/commands/dispatch.py:4001`
- Evidence: `_stuck_refusals` now counts static-check reasons as stuck criteria, but the loader refuses them as keys:
  ```
  no_header -> DispatchConfigError ... got {'no_header': 1}
  model_not_in_lock -> DispatchConfigError ...
  ```
- Why it matters: An operator who sees `STUCK: ... refused as no_header` cannot set its threshold under the name the alarm prints. Trying to stops the dispatch configuration from loading.
- Fix: Define the static-check codes once as a tuple in `core/dispatch.py` and accept them in the validator.

**L8-2**
- Severity: note
- Location: `seldon.yaml:424`
- Evidence: `# update by hand. A selected one always runs under the budget.` In `gate_budget.py:413`, `must_run` is inside the budget and now comes after recent failures, so it can be left out.
- Why it matters: The comment promises more than the code does, and SEL-337 moved `must_run` one place later.
- Fix: Say that a selected one comes next after recent failures, while the budget lasts.

**L8-3**
- Severity: note
- Location: `seldon.yaml:493`
- Evidence: `max_age_s: 172800` is validated (`seldon/core/gate_reach.py:137`) and used by nothing. The file says so and keeps it for rollback to older releases. It predates this change.
- Why it matters: It reads as a limit and is none.
- Fix: Remove it once no release before SEL-297 can be rolled back to.

## Synthesis

**Executive summary**
1. No blocker; two major findings, five minor and three notes.
2. All 17 changed Python modules import alone, and most changed functions did what they state on my cases.
3. A hold placed after a merge-route redrive is ignored, and the branch is merged (L1-1).
4. The signal guard misses `-rcfile` and `-init-file` with one dash, which bash accepts (L3-1).
5. One failed git read can permanently end a task's automatic re-gate (L2-2).
6. One failed `git show` reads as "no cut-over", against that function's own promise (L2-3).
7. The redrive and the relaunch disagree on the current finish after `launch_failed` (L2-1).
8. New stuck alarms use names the configuration refuses (L8-1).
9. The one removed protection I found with no replacement is the hold in L1-1; the budget change is deliberate and recorded.
10. Database, launch and MCP paths were reviewed by reading only.

**Fix first**
1. L1-1: a later hold cancels a waiting merge.
2. L3-1: read bash's one-dash long options.
3. L2-2: separate a git error from "not an ancestor".

**What the suite should add**
- A hold after a merge-route redrive, both by replaced reason and by `accepted -> blocked`: no merge, and the pass says why.
- The one-dash shell options, with `-c`, a here-string and a pipe.
- `is_ancestor` exiting 128: no refusal record, and the next pass tries again.
- `git show` failing on the cut-over commit: an error, not None.
- `--fresh` and `--regate` after `launch_failed` and after `usage_limit`.
- Every criterion `_stuck_refusals` can return is accepted by `load_dispatch_config`.

**Verdict.** `README.md` claims recoverability, auditability and a graph that never becomes inconsistent. In the paths I ran, this span mostly supports that: finished work is no longer redone, waits are named, carried filings are recorded, and the automatic acts leave traceable records. It falls short where an unreadable answer is taken as "no" (L2-2, L2-3), and where a person's later hold does not stop a merge already asked for (L1-1). L1-1 should be fixed before the redrive merge route is relied on. This verdict covers the diff and the code around it, not the whole repository.
