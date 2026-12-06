# RESULT: SEL-157R, SEL-157's after-action report lands from its kept branch

**Done.** SEL-157's two commits were replayed onto this branch by cherry-pick, without conflict, and carry only
`docs/reviews/2026-12-06_after_action/` and SEL-157's own RESULT. **SEL-157 (`6cf58302`) is landed by this task.**
Nothing was re-run, re-measured, extended or edited.

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-06_SEL-157R_sel157s_after_action_report_lands_from_its_kept_branch.md`. It has no addenda. SEL-157's task file and its ADDENDUM 01 were read.
**Recall used:** none. The task file named the branch and the record to confirm it from. The SEL-157 `worktree_kept` hit is that same record.
**Spend:** read at `part_complete` Part A; the line is filled from that record in the next commit.

## The replay

- **Branch confirmed from the record.** SEL-157's only `worktree_kept` event in `.git/seldon/events.jsonl`
  (`e709b295`, 2026-12-06T14:00:40Z, outcome `hard_stopped`, reason `hard_stopped: spend_ceiling`) names branch
  `worktree-cheeky-whistling-flurry`, worktree `.claude/worktrees/cheeky-whistling-flurry`. That matches the task file.
- **Tip before the replay:** `672938c5` (`result(SEL-148): spend line from the part_complete record`).
- **Kept branch's commits past this tip** (`git log HEAD..worktree-cheeky-whistling-flurry`): exactly two,
  `607a10b0` (the report, the evidence scripts and outputs, `wanted.md`, the RESULT) and `29a08f8b` (the spend line).
- **Replayed as** `7af6254a` (from `607a10b0`) and `ad858c08` (from `29a08f8b`). `git cherry-pick` ran cleanly, with
  no conflict and no merge commit.
- **Scope (step 2):** the 34 paths the two commits change are 33 under `docs/reviews/2026-12-06_after_action/`
  plus SEL-157's RESULT in `cc_tasks/`. Nothing else, so every file was carried. After the replay,
  `git diff worktree-cheeky-whistling-flurry HEAD` shows no difference under `docs/reviews/2026-12-06_after_action/`
  or in SEL-157's RESULT. The only differences between the two branches are main's own later commits (SEL-148's
  RESULT, the SEL-157R and SEL-158 task files, REVIEW-014's `review.md`).
- **Acceptance check:** `sh -c "grep -q '^## 7a. The measurement inventory' docs/reviews/2026-12-06_after_action/report.md && test -f docs/reviews/2026-12-06_after_action/wanted.md && test -f docs/reviews/2026-12-06_after_action/evidence/README.md"` exits 0.

## For factory

SEL-157 (`6cf58302`) is landed by this task once the dispatcher merges this branch. The report is
`seldon:docs/reviews/2026-12-06_after_action/report.md`. Its ten-line summary and eight proposed tasks (not filed)
are in SEL-157's "For factory" section, quoted below unchanged.

## SEL-157's RESULT, carried forward

SEL-157's RESULT is carried unchanged in its own file,
`cc_tasks/2026-12-06_SEL-157_after_action_on_2026_12_01_to_12_06_what_went_wrong_in_what_order_what_fixed_it_and_how_a_fix_reaches_the_front_of_the_queue_RESULT.md`.
Its body follows verbatim below its title line, quoted so its own header lines are not read as this task's. Its
"For factory" section (the report's ten-line summary and the eight proposed tasks, none filed) is SEL-157's own.

> **Done.** The report is `docs/reviews/2026-12-06_after_action/report.md` (400 lines, findings first). Every number
> in it comes from a script under `docs/reviews/2026-12-06_after_action/evidence/`, whose saved output sits beside
> it; `evidence/README.md` maps each script to its section. `docs/reviews/2026-12-06_after_action/wanted.md` lists
> what should be fetched. Nothing was changed outside that folder and this file, nothing was written in any other
> repository, no task or Issue was filed, and nothing was fetched.
>
> **Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-06_SEL-157_after_action_on_2026_12_01_to_12_06_what_went_wrong_in_what_order_what_fixed_it_and_how_a_fix_reaches_the_front_of_the_queue.md`, with its ADDENDUM 01 (the measurement inventory, step 7a), read first and done as a section of the same report.
> **Recall used:** seldon:2026-12-06_SEL-154_sel_149_s_bounded_lock_test_is_reproduced_alone_on_main_and_on_sel_145_RESULT (it names the cause in timeline row 16), seldon:AD-037-R25 (the andon's rule, in section 3's table). The other six hits did not change the approach.
> **Spend:** 1,284,831 tokens at `part_complete` Part A (est. 1.0M; over by 28%, read after the last step was written, so no step was cut), wall 2,961 s as that record reads it. Two helper sessions report 252,867 and 114,630 tokens; whether the reading includes them was not checked.
>
> ## Part A
>
> Steps 1 to 9 and step 7a were all reached. What each rests on:
>
> - **Scripts** (`evidence/s0` to `s7a`, with `lib.py` and `run_all.py`): read the four event stores (seldon's at
>   `.git/seldon/events.jsonl`, the other three tracked files), the pass logs, git, the task files and factory's
>   `state/` files. Zero unparsed lines in any of the four stores. Saved outputs are the last full run, 13:51Z.
> - **Prose** was read by a helper session and written to `evidence/prose_leads.md` (412 lines, each fact with file
>   and line): factory handoffs FCT-12 to FCT-15, the results of factory FAC-294, FAC-295 and FAC-296, and the
>   `for_operator` notes. The timeline's task and stop times were then read from the stores by script; the prose
>   supplies "noticed by" and "cause named" where the stores hold neither.
> - **Published work** was read by a second helper session from held copies only: 154 Library queries
>   (`evidence/library_find.txt`) and notes with page and quotation (`evidence/published_work_notes.md`). I spot
>   checked one quotation against its held copy and did not re-read the rest.
> - **The dispatcher's ordering** was read in `seldon/core/dispatch.py` (`fifo`, `finished_first`,
>   `plan_launches`, `evaluate`) and `seldon/commands/dispatch.py`.
>
> FCT-16's leads, re-measured (step 4): factory's whole suite in the window's last 48 hours ran 99 times for 19.6
> hours at a median 11.9 min, 70 for check-ins (lead: 109, 20.9 h, 11.5 min, 79, over a later 48 hours); factory's
> main took 1,101 commits in those 48 hours (lead: 1,267); the gate trigger comment is dated 2026-11-27 and nothing
> read gate seconds; the stop file was placed once, by him, at 02:42:01Z on 12-06. The two-writers scratch test
> (194 lock errors in 300 tries) was not re-run: it would write, and the task is read only.
>
> ## Checks
>
> The task declares no `check:` line for Part A. What I verified myself before writing this:
>
> - every step script exits 0 under `run_all.py` (12 scripts; the last full run is the saved outputs);
> - the report is 400 lines (limit 400); section 7a is 60 lines (limit 60); section 8 is 40 lines (limit 40);
> - each figure in the report was compared with the saved output it cites after the first draft. That pass found
>   and corrected seven: the count of `precedes` edges (223, not 232, and 86 by hand, not 79), the evidence-folder
>   total (489, not 494), the held-alarm count (95 over four repositories, not 73 over two), the dirty paths of
>   timeline row 2 (the store and the grants file, not the store alone), the hours finished work waited (215 over
>   an hour, of which red re-gates are 120), the before-and-after split of section 7's fixes (5, 4, 3), and one
>   class mix-up in SEL-147's row;
> - `git status` shows changes only under `docs/reviews/2026-12-06_after_action/` and this file.
>
> ## Not done, and what could not be computed
>
> - **The stale MCP server refusing every call:** no record. Nothing in the four repositories dated in the window
>   names it but the task file; seldon's `.seldon/mcp_stale.jsonl` was last written 2026-10-20; the Desktop
>   application's own seldon MCP log has no line saying stale or not current from 12-01 on.
> - **Hours a lane sat idle with ready work:** an upper reading only (no session running while a later-launched
>   task was already filed). The true figure needs the pass logs' deferral lines; factory's `silent_intervals.py`
>   reads them and I did not run another repository's script.
> - **A refusal class that began at a seldon merge:** cannot be shown; no record says which release a pass ran.
> - **Recurrence while a fix waited** for 43 of 135 fix tasks: they name no class the register holds.
> - **Tokens** for 31 launches with no reading. The window has 28 sessions the usage limit ended; whether they are
>   the same launches was not checked.
> - **The 78 `release_rolled_back` records:** counted, cause not read.
> - **Five reported numbers traced, not re-run:** I did not run factory's own scripts (their writes were not read),
>   so "recomputable" in the lineage table means the script and its inputs are on disk.
> - The trace times in the lineage table were not clocked; the table says what each trace took instead.
>
> ## What to know about this run
>
> - Two helper sessions did the prose extraction and the held-copy reading; they report 252,867 and 114,630 tokens.
>   If the `part_complete` reading above does not include them, the task's true spend is that much higher.
> - The spend passed the 1.0M estimate. The task's stop rule (stop at the end of the step in hand) had nothing left
>   to stop: the reading was taken after step 9 and the checks. Most of the overrun is the figure-by-figure
>   comparison of the report with the saved outputs and the trimming to 400 lines.
> - `evidence/s5_mcp_stale.py` reads one file outside the four repositories (the Desktop application's log of the
>   seldon MCP server) and prints a count only. It found nothing.
> - The failure-class register dates a fix at its filing, not its landing. Every "instances since the fix" it
>   shows includes the time the fix waited. The report's own recurrence counts use filing-to-merge instead.
>
> ## For factory
>
> The report is `seldon:docs/reviews/2026-12-06_after_action/report.md`; the numbers' scripts and outputs are in
> `evidence/` beside it, and `wanted.md` lists 15 works to fetch and two notes that are not fetches.
>
> Ten lines:
>
> 1. A fix waits like any other task: seldon 8.3 h median from filing to launch against 8.4 h for other work, squiddy 11.3 against 11.4, factory 1.0 against 4.9. The dispatcher orders by filing time; nothing puts a line fix first.
> 2. The errors mostly did not repeat while fixes waited: 24 recurrences over 135 fix tasks, 11 of them in one (seldon SEL-147, the merge gate imports the branch's own seldon: 28 hours from filing to landing).
> 3. The longer waits are the filing before the fix task (61 filings open in seldon in the window, median age 56 h, 36 open at its end) and finished work that did not land (31 waits over an hour, 215 hours, 120 of them red re-gates).
> 4. The sensors mostly worked: 11 of the 14 longest not-landed waits were named in a check-in or a thread's task inside an hour and still waited 5.6 to 30.3 hours. What is missing is the act after the reading.
> 5. Truly unread: the week's usage (14 h), factory's gate growing from 51 s when its trigger was written on 11-27 to a median 773 s on 12-05, tasks filed into a stopped repository (7.7 h), and a stale MCP server of which no record exists.
> 6. Nothing stopped a line but him: 0 andon stops, `factory_stop.py` never ran, and factory FAC-296 (why seldon holds forty filings behind one lane) had leave to stop seldon and did not.
> 7. Seldon's lane had a session running 90% of the window. Of 105.5M tokens read, 61% changed the machine, 20% recorded it, 19% changed a product; 740 tasks were filed for 674 merged in the week.
> 8. Every repository imports seldon's live checkout; since 12-03 a release is promoted at each seldon merge, 38 in 3.75 days. One red main in factory (7 gates of 7 tasks, 2.0 h) began at seldon c1203cc0.
> 9. Factory ran its whole suite 220 times (34.7 h), 159 for check-ins that write task files; 77% of its 3,183 commits on main were the machine's own record. Factory FAC-312 (the gate runs what a change touched) merged after the window and is not yet measured.
> 10. Measurements: the event stores are organized and everything here was recomputed from them in minutes; what is built on them is overwritten, untracked or in one-time evidence folders, and no number is computed weekly and kept. Eight weekly numbers are proposed with their values for weeks 45 to 49 (report section 7a).
>
> Proposed tasks (not filed; each with the number that would show it worked, in report section 9):
>
> 1. A red at the merge gate that is also red on main or in another task's gate inside 24 hours is recorded as main's red, and the kept branch is re-gated by code when it clears. Number: 19 shared reds of 321 whole-suite gates; 215 not-landed hours.
> 2. A named class of task, fixes for a failure class that has recurred, is ordered first, the class named once in configuration. Number: its median wait under 1 hour; recurrences between filing and landing, 24.
> 3. The dispatcher holds new build launches when one failure class recurs a stated number of times in a stated time. Number: stops placed by the machine against by him, 0 against 1.
> 4. A not-landed finish that a check-in names gets an act or an owner inside a stated time, and that time is recorded. Number: now minutes to name, a median 5.2 h to the next act.
> 5. No launch into a known limit; what a limit refused is relaunched after the reset. Number: sessions ended with no result in the hour after a limit, 28.
> 6. Seldon releases reach consumers in batches after each consumer's own gate has run on the candidate. Number: releases a day, 10; consumer red gates inside 2 hours of one, 7.
> 7. The other three event stores leave the working tree as seldon's did. Number: dirty-tree notices, 46; the record's share of factory's commits, 77%.
> 8. One tracked, append-only weekly file holds the eight numbers, and the register dates a fix at its landing. Number: weeks with all eight on file.
