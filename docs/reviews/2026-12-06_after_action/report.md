# After action, 2026-12-01 to 2026-12-06: seldon, factory, squiddy, critical-thinking-ai

Task SEL-157 (this after-action study) and its ADDENDUM 01 (the measurement inventory). Read only. Window:
2026-12-01T00:00Z to 2026-12-06T07:00Z, 127 hours. Times are UTC; EST is UTC minus 5. Every number was computed
by a script in `evidence/` from the event stores, pass logs, git and factory's `state/` files as they stood at
13:51Z on 2026-12-06 (the last full run); each script's output is beside it as `<script>.out.txt` (`evidence/README.md`).

## Findings first

His five suppositions of 2026-12-06 06:19 EST, each against the record.

1. **"We'd write the improvement ... and it would take a while to land. Meanwhile, we'd continue all the errors."**
   Supported for the wait, mostly not for the repeated errors. In seldon and squiddy a fix waits exactly as long
   as any other task: seldon 8.3 h median from filing to launch for 42 fix tasks against 8.4 h for 52 others, with
   a median of 7 other tasks launched in between; squiddy 11.3 h against 11.4 h. The dispatcher orders by filing
   time and nothing in it knows a fix for the line from feature work (section 3). But the failure-class register
   counts only 24 recurrences of a fault while its fix waited, across 135 fix tasks, 11 of them in one task. The
   longer wait is before the fix task exists: a fault found in one repository is first a filing in another, and
   the 61 filings open in seldon during the window had a median age of 56 hours, 36 still open at its end.
2. **"The need to stop the assembly line."** Supported. Nothing stopped a line in the window except him. No
   session and no thread pulled the andon (0 `session_stop` records of kind andon), factory's one-stop script
   `factory_stop.py` never ran (it leaves `state/factory_stop.json`; there is none), and the diagnosis that was
   allowed to stop seldon's line (factory FAC-296, why seldon holds forty filings behind one lane) found the
   lane busy 21.1 to 22.5 hours of 24 and wrote "Not stopped".
3. **"Silent failures ... we didn't have the right sensors."** Corrected by the record. Of the 14 longest waits
   of finished work that did not merge, 11 were named in a check-in or a thread's task within one hour (7 within
   ten minutes), and they still waited 5.6 to 30.3 hours. The sensor read it; nothing acted on the reading. Four
   episodes were truly unread (section 5): the week's usage, factory's growing gate, returns filed into a
   stopped repository, and the stale MCP server (no record found).
4. **"Collisions ... the machinery that builds the machines."** Supported. Every interpreter the dispatchers use
   imports seldon from seldon's own checkout, and since 2026-12-03 06:13Z a new seldon release is promoted to all
   consumers at each seldon merge: 38 in 3.75 days. One red main in factory began 35 minutes after a seldon merge
   (seldon c1203cc0) and failed 7 gates of 7 tasks. Two writers on one git index made the dirty tree of 12-04.
5. **"That's all it is, scheduling."** Half supported. Seldon's one lane had a session running 113.8 of 127
   hours (90%), and a queue grows steeply near full use. The load is the other half: of 105.5M tokens read from
   the launch records, 61% changed the machine, 20% recorded it and 19% changed a product; 740 tasks were filed
   for 674 merged in the week; factory ran its whole suite 220 times (34.7 h), 159 of them for check-ins.

## 1. Timeline

`evidence/s1_stops.py`, `evidence/s1_task_times.py`; where the store holds no noticed-by or cause, from
`evidence/prose_leads.md` (H12 to H15: handoffs FCT-12 to FCT-15; R294 to R296: the three diagnosis results). A
"check-in" is one of factory's OODA tasks, filed by its coordinator tick.

| # | where | what stopped | began | noticed, by | cause named | fix filed | fix landed | stopped for |
|---|---|---|---|---|---|---|---|---|
| 1 | seldon | SEL-076 (merge evidence is an allow-list of declared commands) merge-blocked, red re-gate, twice | 11-30 17:25; 12-01 06:55 | 12-01 10:59, the Desktop thread (it filed the replay) | not stated | SEL-076R and SEL-090, both "lands SEL-076 from its kept branch", 12-01 10:59 and 15:01: one piece of work filed twice | 12-01 13:45 and 12-02 00:39 | 17.7 h from the second block to SEL-090's merge (H12 says 26 hours) |
| 2 | factory | dirty tree, 4 episodes and 38 refusal notices; over the window the dirty paths were the tracked event store (28 notices) and the week's grants file (10) | 12-01 10:00; 12-02 01:50, 06:43, 07:36 | the dispatcher's own stuck notice, at once | 12-02: a tracked file that many processes write (the register's class) | SEL-103 (the command that moves seldon's event store out of the working tree) 12-02 13:14 | 12-03 00:56; seldon's store cut over 12-03 04:53; factory still tracks its store | notices carry no end time |
| 3 | squiddy | REVIEW-006 (a code review) could not land in four tries: stop gate unpassed twice, then uncommitted ledger twice | 12-01 14:34 | 12-01 15:04, check-in OODA-150 | 12-02 (H12): the kit-pass check writes a ledger line after the session ends | SQ-177 (record-pass on a covered commit reads the pass) 12-03 03:28 | 12-03 11:37 | 27.1 h over four tries |
| 4 | factory | lane idle with work filed: a date-gated task (FAC-173, a recount due in 14 days) first in line, then tasks marked exclusive waiting on each other | 12-02 07:48 | 12-02 11:39, the Desktop thread FCT-12 | 12-03 (H13): the tick's templates marked tasks exclusive | FAC-185, FAC-189 (the age watch reads a pass that launched nothing) 12-02 13:00, 14:37; FAC-200 (templates stop marking tasks exclusive) 12-03 03:27 | 12-02 18:55, 23:46; 12-03 06:20 | 3.9 h idle; 122.7 task-hours of waiting in 24 h (H13) |
| 5 | squiddy | SQ-172 (the merge round's kit-pass limit) merge-blocked, uncommitted ledger | 12-02 19:04 | 12-02 19:10, check-in OODA-197 | as row 3 | SQ-172R (lands it from its kept branch) 12-02 19:14 | 12-03 04:53 | 10.9 h |
| 6 | critical-thinking-ai | CTAI-067 (the works named for chapters 3 and 14) merge-blocked on a red that was on main | 12-03 08:56 | 12-03 09:02, check-in OODA-221 | 12-03 11:39, by CTAI-068 (the red reproduced on main) | CTAI-068 12-03 09:08 | 12-03 11:39; CTAI-067 merged 18:36 | 8.8 h |
| 7 | seldon, squiddy | work merged but its task not completed for want of a return: seldon SEL-112, 113, 115, 116, 106; squiddy SQ-180, SQ-183 | 12-03 18:17 on | not stated | the finish is recorded `return_unfiled` and the task stays open | squiddy SQ-195 (complete them on a full gate of main) 12-04 07:57; seldon SEL-139 | 12-05 00:12 (SQ-195) | 23.8 to 37.9 h each in seldon; 59 and 61 h in squiddy |
| 8 | seldon | SEL-136 (the network header holds the MCP resource tools) merge-blocked, red re-gate | 12-04 19:43 | 12-04 20:01, check-in OODA-279 | 12-04 20:06 | SEL-147 (the merge gate imports the branch's own seldon in every subprocess) 12-04 20:06 | 12-06 00:12; SEL-136 merged 12-06 04:47 | 30.3 h, the longest |
| 9 | all four | the weekly usage limit: 28 sessions ended with no result (seldon 9, factory 15, squiddy 2, critical-thinking-ai 2) | 12-05 01:01 to 01:58 | that evening, him and FCT-14 (H14) | the provider's weekly limit; nothing read the usage before launching | a seldon filing of 12-05 (a refused launch is not relaunched at the reset), open | not landed | 20 of 28 relaunched, median 2.6 h later, longest 20.7 h; 8 not relaunched in the window |
| 10 | critical-thinking-ai | CTAI-078 (lifts a wait on squiddy) merge-blocked, red re-gate; the red was on main | 12-05 01:03 | 12-05 01:12, check-in OODA-283, which itself died at the usage limit at 01:16; the age watch at 16.9 h (R296) | 12-05 23:39 (R296) | redriven by check-in OODA-321 at 18:32; FAC-308 (a change whose check-in ended without judging it is offered to the next) 12-05 23:22 | CTAI-078 merged 19:34; FAC-308 not landed | 17.5 h |
| 11 | factory | dirty tree: a review task file staged and not committed; 8 tasks refused | 12-05 04:13 | 04:13 stuck notice; FCT-14 cleared it by hand 04:24; he saw it 04:31 (R294) | 12-05 19:05 (R294): two writers on git's index inside one second | SEL-149 (a filing whose commit did not happen leaves no registered uncommitted file) 12-05 04:33; SEL-153 (the dispatcher's record commits wait for a held index) 18:39 | 12-05 20:21; 12-06 08:06 | 6 min of notices; SEL-149 waited 13.9 h to launch |
| 12 | factory | check-in day limit of 40 reached; later changes wait for the next UTC day | 12-04 22:00; 12-05 20:33 | a `for_operator` note, at once | by design | FAC-310 (the tick waits a group interval before filing a check-in) 12-06 | not landed | 2.0 h and 3.5 h |
| 13 | factory thread | the week's usage not read by the coordinator or shown to him | about 12-05 04:45 | 12-05 18:44, him | 12-05 19:54 (R295): 135 readings lay in 71 session logs and nothing read them | FAC-301 (the week's use is one small file the pages job writes), FAC-302, FAC-305 (the bank holds a reading) 12-05 19:46 to 21:40 | 12-06 00:59, 01:42, 03:00 | 14 h (R295) |
| 14 | factory | OODA-306 (a return numbered as a check-in) merge-blocked: it wrote outside its lane | 12-05 11:09 | 12-05 11:33, check-in OODA-310 | 12-05 23:39 (R296) | FAC-307 (supersede it; FAC-282 had landed its work) 12-05 23:20 | 12-06 00:02 | 12.7 h |
| 15 | factory | main red: seldon's SEL-146 (a check that needs a shell is refused in every project) merged; factory's parts-gate test failed in 7 gates of 7 tasks | 12-05 18:15 (seldon c1203cc0) | 12-05 18:50, first red gate; check-in OODA-322 inside the hour (H15) | 12-05 19:09 | FAC-300 (factory's test calls seldon's refusal as it now is) 19:09; FAC-303 (redrive the blocked tasks) 20:12 | 12-05 20:17; 20:43 | 2.0 h red |
| 16 | seldon | SEL-145 (regate reports a merge that changed seldon) and SEL-148 (a filing that quotes a plan item) merge-blocked, red re-gate | 12-05 22:28; 12-06 01:47 | 12-05 23:22, a filing | SEL-154 (a timing race in SEL-149's lock test) | SEL-154 | SEL-145 merged 12-06 12:08; SEL-148 not landed | 8.5 h; over 5.2 h |
| 17 | factory, critical-thinking-ai | one build lane, on his word | 12-05 20:20 | him | a hold, not a fault | FAC-304 (factory runs one task at a time) 12-05 20:21 | 12-05 22:46 | in force |
| 18 | all four | his stop: a stop file in each repository | 12-06 02:42:01 | the dispatchers read it at 02:49, 02:51 and 03:05 | "he could not tell what the machine was doing" (the task) | none | lifted by FCT-16: seldon 03:31, factory 10:28, critical-thinking-ai 13:17; squiddy still stopped at 13:37 | 0.8 h, 7.8 h, 10.6 h, open |
| 19 | factory | tasks filed into the stopped repository: FAC-311 (squiddy's answer to a filing), FAC-313, FAC-314 (returns from seldon sessions) | 12-06 02:44, 06:04, 06:45 | not raised; FCT-16 held them by hand at 10:28 | not read by this task | none found | open | 7.7 h for the first |
| 20 | Desktop | a stale MCP server refusing every call | no record | no record | no record | none found | none found | cannot be computed: no file in the four repositories, and no line of the Desktop app's seldon MCP log from 12-01 on, records it |

## 2. How long a fix waited

`evidence/s2_fix_waits.py`. A fix task: filed or first launched in the window, not a filing, with a `Failure
class:` or `Lands:` header, a filing it answers, or the word fix in its title. There are 135.

| repository | fix tasks | filed to launch, median / 80th / max h | launch to merge, median h | other launches in between, median | other tasks, filed to launch median h | check-ins |
|---|---|---|---|---|---|---|
| seldon | 42 | 8.3 / 11.9 / 24.8 | 1.5 | 7 | 8.4 (n=52) | none |
| factory | 58 | 1.0 / 5.3 / 112.5 | 0.4 | 5 | 4.9 (n=159) | 0.08 (n=199) |
| squiddy | 28 | 11.3 / 19.3 / 49.4 | 1.5 | 6 | 11.4 (n=37) | none |
| critical-thinking-ai | 7 | 2.5 / 8.2 / 9.4 | 1.4 | 1 | 3.0 (n=66) | none |

Not merged under their own task by the window's end: seldon 8 of 42, factory 7 of 58, squiddy 5 of 28. The ten
longest waits from filing to first launch (row 1 is a measuring caveat: a superseded task that never launches
is counted to the window's end):

| # | task and what it was meant to fix | wait h | then | others launched in between | recurrences while it waited |
|---|---|---|---|---|---|
| 1 | factory FAC-158 (a third task refused for a governing note with no prior-art verdict) | 112.5 | never launched; superseded 12-01 20:48, so 6.3 h as a live task | 375 | no class header |
| 2 | factory FAC-231 (a fix that undid a safeguard goes on the anti-patterns page) | 55.5 | not launched | 190 | no class header |
| 3 | factory FAC-238 (the age watch reads the dispatcher's filed verdict work as acting on a refused task) | 54.0 | not launched | 180 | 0 |
| 4 | squiddy SQ-188 (the kit rules on a docling signal death on a PDF with a text layer) | 49.4 | merged 1.6 h after launch | 33 | no class header |
| 5 | squiddy SQ-187 (an entry whose skip-text reparse refuses a claim keeps its own setting) | 47.8 | merged 1.5 h after launch | 32 | no class header |
| 6 | squiddy SQ-186 (one entry is read with full-page OCR when its text layer splices columns) | 32.1 | not merged | 19 | no class header |
| 7 | squiddy SQ-182 (a wrong descriptive field of an in-graph entry is corrected by a revision) | 31.7 | merged 1.6 h after launch | 19 | no class header |
| 8 | squiddy SQ-181 (retire and texts-held leave no state the release stops on) | 30.0 | merged 1.6 h after launch | 18 | no class header |
| 9 | seldon SEL-151 (the outage test creates the per-process test database it reads) | 24.8 | merged 0.5 h after launch | 13 | 0 of its class's 2 |
| 10 | seldon SEL-150 (the event-store cut-over accepts a tree whose only dirt is the store) | 23.5 | merged 1.2 h after launch | 12 | 0 |

Recurrence, from the failure-class register (`factory/state/failure_classes.json`, 172 classes) and the refusal
records it reads: 92 of the 135 fix tasks name a class the register holds. Between filing and merge their classes
recurred 24 times in all, in 9 tasks. The largest: seldon SEL-147 (the merge gate imports the branch's own
seldon), filed 12-04 20:06, killed at launch by the usage limit, relaunched 12-05 22:34, merged 12-06 00:12: 28
hours from filing to landing and 11 red re-gates of its class in that time. Next: factory FAC-300 (the parts-gate
test, timeline row 15), 5 recurrences in 1.1 h. Forty-three fix tasks name no class or one the register does not
hold, so their recurrences cannot be counted.

**Plainly:** the record supports "a fix waits behind the backlog" in seldon and squiddy (8 and 11 hours a hop,
the same as feature work) and not in factory (1.0 h, faster than its other work). It supports "meanwhile the
errors continue" for one class, red re-gates, and not in general. It also shows two delays he did not name: the
filing that precedes a fix task (median 56 h open in seldon, 65 h in squiddy) and finished work that did not land.

## 3. How the next task is chosen

From `seldon/core/dispatch.py` (`evaluate` line 3231, `fifo` 3486, `finished_first` 3505, `plan_launches` 694)
and `seldon/commands/dispatch.py` line 289. Uses counted by `evidence/s3_mechanisms.py`.

1. Each pass, every open task with a source file is tested on its criteria (state, predecessors, spend band,
   network, clean tree, stop file, disk, prior-art holds, waits); a task failing any one is not a candidate.
2. Candidates are sorted first-in-first-out by the time they were filed, and by nothing else: the code says "a
   priority field would be a value nobody measured" (DN-006 decision 9).
3. Two classes go ahead of that order: tasks whose name matches a repository's coordination lane (factory's
   check-ins, `^OODA-\d+`, one reserved slot), and, since seldon SEL-142 merged on 12-05 12:13Z, finished work
   waiting to land (a kept branch that still exists, or a task with a `lands` edge).
4. Walking that order, a task launches if a slot is free (`max_parallel`, 1 in all four repositories at the
   window's end) and it overlaps nothing running or waiting ahead of it; a waiting task marked exclusive
   reserves everything behind it.
5. Nothing lets a fix for the line itself go ahead of feature work. A fix is ordered by when it was filed.

| mechanism | what it is in code | hard or advisory | use in the window |
|---|---|---|---|
| `precede` (a `precedes` edge) | holds the successor until the predecessor is terminal; moves nothing forward | hard hold on the successor | 223 edges made (86 by a thread or by hand). FCT-15 "put one ordering edge in seldon without reading how it picks its next task; it delayed one task and moved none" |
| `After:` header | becomes a `precedes` edge at registration | hard | on 209 task files; used as intended |
| `Lands:` header (a `lands` edge) | puts the task in `finished_first` | moves forward | 3 edges. Factory FAC-307 quoted a `Lands:` line in its text and got a wrong edge that moved it ahead of FAC-298 (R296) |
| wait-on | fails criterion c17 until the named thing is true | hard | 11 stuck notices `waits_on_unsatisfied`; a check-in held 20 min behind one |
| `blocked` state | not a candidate until redriven | hard | 99 moves to blocked, 97 by the dispatcher; 53 redrives, all by a session, a thread or him, none automatic in the window |
| the coordination lane | a reserved slot, exempt from exclusive holds | moves forward | factory only: check-ins launched a median 5 min after filing while builds waited 4.9 h |
| `Exclusive: yes` | waits for everything running; everything behind waits for it | hard | on 263 of 719 task files (215 in factory). Timeline row 4: four tasks each waiting "exclusive" on four others |
| premise with a date | the task is a candidate that cannot launch and still holds its place | hard, unintended | FAC-173 held factory's queue 3.9 h (row 4) |
| the stop file | criterion c8: nothing launches; running sessions finish | hard | placed once, by him (row 18). Tasks kept arriving in the stopped repository (row 19) |
| the andon (`seldon dispatch stop`) | stops a running session at its next tool call; that launch is never merged | hard | 0 uses. The 7 session stops were the dispatcher's own: 6 spend ceilings, 1 classifier breaker |

## 4. Where the time went

`evidence/s4_where_time_went.py`. Window of 127 hours.

| | seldon | factory | squiddy | critical-thinking-ai |
|---|---|---|---|---|
| sessions finished; session hours | 111; 89.7 | 413; 113.8 | 64; 96.6 | 74; 62.3 |
| hours with a session running (two or more) | 113.8 (3.2) | 98.4 (58.8) | 111.3 (0) | 82.9 (0) |
| whole-suite gate runs; hours; median | 41; 24.0; 38 min at merge | 220; 34.7; 8.4 min | kit pass: 10 recorded, 10.4 h, 63 min | 49; 14.8; 17.5 min |
| scoped gate runs; hours | 41; 2.7 | none: no slices declared | none | none |
| red whole-suite runs | 8 | 15 | not in `gate_run` | 4 |
| finished with a result, not merged: episodes; hours to the next act | 11; 82.4 | 27; 86.7 | 9; 55.0 | 8; 57.4 |
| merged, task not completed for want of a return: hours | 167.0 (5 tasks) | none | 119.8 (2 tasks) | none |
| no session running while a later-launched task was filed, h | 13.2 | 25.9 | 10.7 | 24.7 |
| tokens read from launch records | 18.82M | 56.67M | 11.21M | 18.82M |
| launches with no token reading | 10 | 17 | 2 | 2 |
| commits on main (the machine's `record` and `register` commits) | 1,077 (815) | 3,183 (2,464) | 669 (442) | 545 (378) |

The idle row is an upper reading: a task waiting on a declared predecessor or another repository's lease counts
as filed work. Truly ready idle hours need the pass logs (factory's `silent_intervals.py`, not re-run here).

Factory's whole suite, re-measured against FCT-16's leads: in the last 48 hours of the window 99 runs, 19.6
hours, median 11.9 min, 70 of them for check-ins (FCT-16 read 109, 20.9 h, 11.5 min, 79 over a later 48 hours).
Over the window, 159 of 220 runs (24.8 of 34.7 hours) were for check-ins. A green run took a median 14 s on
11-25, 266 s on 11-30, 311 s on 12-02, 466 s on 12-03, 611 s on 12-04 and 773 s on 12-05. Factory's main took
1,101 commits in the window's last 48 hours (FCT-16: 1,267 in its 48); over the window 77% were the machine's
own record. Seldon's fell from about 280 a day to about 80 once its store left the working tree on 12-03.

Tokens by kind of task, all four (105.52M): build 54.16M (51%), check-in 18.19M (17%), review 15.44M (15%),
diagnosis 8.71M (8%), fixes of review findings 5.95M (6%), filing answers 1.70M, returns 1.25M. By what the task
changed: the machine 64.40M (61%), the record of the machine 21.14M (20%), a product 19.97M (19%). Per
repository the product share is squiddy 69%, critical-thinking-ai 50%, factory 5%, seldon 0% by definition. The
rule is in the script's head: a task changes a product when its `Touches:` header names the kit, the book, a
graph or a corpus. Not counted: the kit's own model calls outside sessions (factory's bank shows 3.74M for
factory's graph and 0.36M for critical-thinking-ai's in the week from 12-05 02:00Z).

## 5. Silent failures

An episode belongs here if work was stopped or wrong for over an hour before anything raised it.

| episode | how long unraised | what a sensor had to read | was that reading on disk then | a watch now |
|---|---|---|---|---|
| the week's usage unread (row 13) | 14 h | the provider's `rate_limit_event` in each session log | yes: 135 readings in 71 logs (R295) | yes since 12-06 00:59: `state/week_latest.json`, written at every pages build (FAC-301). Nothing holds a launch on it yet |
| usage limit kills sessions (row 9) | none: seen at once | the same reading, before launching | yes | no. 28 sessions were launched into the limit |
| the dirty tree of 12-04 (row 11) | none: 6 min of notices; its cause took 14.9 h | git's index lock, at the moment two writers meet | no: an `index.lock` leaves no record | partly: the filing side waits for the lock (SEL-149), the dispatcher side since 12-06 08:06 (SEL-153). No count of collisions is kept |
| the two merge blocks of 17 hours (rows 10, 14) | 7 min and 24 min to a check-in; 16.9 h to the age watch; 17.5 h and 12.7 h to an act | the finish record and whether main was red at its base | yes, both | the age watch exists and fired late: its threshold for a red re-gate is read from history, 16.8 h. A check-in that names a change counts it as delivered (R296) |
| factory's gate growing (section 4) | 9 days, 11-27 to 12-06 | `gate_run.seconds` by day | yes, every run | no. The trigger was a comment in `seldon.yaml` of 2026-11-27, "declare slices ... when the whole suite stops being cheap" (51 s then). No script compares gate seconds with anything. FAC-312 (factory's merge gate runs what a change touched) merged 12-06 12:59, after the window |
| a stale MCP server refusing every call | cannot be computed | the server's refusals | no record found (`evidence/s5_mcp_stale.py`) | none found |
| returns filed into a stopped repository (row 19) | 7.7 h | the stop file, read by the writer of a return | yes | none found |
| merged work not completed (row 7) | 24 to 61 h | a merged finish whose task is still open | yes (`return_unfiled`) | the outcome is recorded; nothing acts on its age |
| lane idle behind a date-gated task (row 4) | 3.9 h | a pass that launched nothing with candidates waiting | only in the pass log | yes since 12-02 18:55 (FAC-185) |
| the machine asleep or no dispatcher firing | 17 gaps over 30 min, 13.4 h in all, longest 1.5 h | the pass logs | yes | none; three sleeps of 27 to 49 min are in the gate records (`evidence/s5_asleep.py`) |

The pattern across the table: the readings were on disk in 8 of 10 rows. What was missing was not the sensor but
either a reader of it (usage, gate time, the stop file) or an act that follows the reading (the merge blocks).
Of the 95 held alarms the four dispatchers raised in the window, none is marked escalated.

## 6. The machine that builds the machines

`evidence/s6_machine_that_builds.py`.

- **Pinned or live.** `import seldon` resolves to `/Users/brock/GitHub/seldon/seldon/` under all three
  interpreters (anaconda's, squiddy's, seldon's): an editable install of the live checkout. Factory's and
  critical-thinking-ai's launchd jobs run `seldon/scripts/jobs/seldon_dispatch.sh` out of seldon's live checkout;
  squiddy runs its own job script. Since seldon SEL-114 (a dispatcher process runs one promoted release) merged
  on 12-03 06:08, sessions carry a release directory named by commit on their path. It is a pin that moves at
  every seldon merge, not one a consumer chooses: 38 releases promoted in 3.75 days, each smoke-run in eight
  repositories, and 78 `release_rolled_back` records "by command" whose cause was not read. Sessions in seldon
  and factory ran 36 different releases, squiddy 31, critical-thinking-ai 18. In factory 139 stop gates in the
  window ran seldon's live checkout (those before 12-03 among them; the split was not computed).
- **Count.** Seldon's main took 78 commits touching `seldon/` in the window. Times a seldon merge changed
  another line's behaviour that the record can show: 38 promoted releases (each changes the code every
  consumer's next session runs), and 1 red main: seldon c1203cc0 (SEL-146) at 12-05 18:15, factory's
  `tests/test_fac279_parts_gate.py` red in 7 gates of 7 tasks from 18:50 to 20:29. Four more failing files in
  factory were red under two tasks each. With a release promoted about every 2.4 hours, a red's nearness in time
  to one shows nothing. Two of those test files name seldon (`test_fac198_quiet_window.py`, `test_fac72.py`);
  the second was factory's own (FAC-277, a README line), the first is not established. A refusal class that
  began at a seldon merge: none could be shown; the stores do not record which release a refusing pass ran.

## 7. Anti-patterns, discoveries, fixes, what is left

**Anti-patterns** (count in the window; one example).
- Noticed, not acted on: 11 of the 14 longest not-landed waits. CTAI-078, named in 7 min, landed after 17.5 h.
- A fix queued like a feature: 135 fix tasks, none ordered ahead. SEL-147, 28 h.
- The whole suite for a change that touches no code: 159 factory runs, 24.8 h.
- One piece of work filed twice or more: SEL-076R and SEL-090 (row 1); three tasks on one plan item (H14).
- An ordering tool that can only hold work back, used to move it forward: 86 hand-made `precedes` edges; FCT-15's.
- Exclusive by template: 263 of 719 task files (row 4). Launching into a known limit: 28 sessions on 12-05.
- The machine's code changed under running lines: 38 releases; row 15.
- Recording as the main product: 77% of factory's commits; 20% of tokens. A red on main charged to the branch that met it: 19 of the week's 30 red whole-suite gates (section 7a, N4).

**Discoveries.**
- Seldon's lane is saturated (90% busy), its wait the same for every kind of task; for a fault found in another
  repository the filing step, not the queue, is the longest wait.
- Factory's own fixes are fast (1.0 h); its cost is the gate and the record.
- Two writers in one checkout collide on git's index; two worktrees do not (R294; FCT-16's scratch test).

**Fixes that landed, and what each was measured to change.**

| fix | landed | measured |
|---|---|---|
| factory FAC-163 (the age watch: waiting work is found by code) | 12-02 02:23 | before: 1,412 silent hours in 14 days, 921 ended by a person. After: not yet measured (the recount task was withdrawn) |
| factory FAC-200 (templates stop marking tasks exclusive) | 12-03 06:20 | before: 122.7 task-hours of waiting in 24 h. After: two tasks side by side at 11:38Z 12-03 (H13); hours with two or more sessions, 58.8 in the window |
| seldon SEL-103 (seldon's event store leaves the working tree) | 12-03 00:56 | seldon's commits on main fell from about 300 a day to 80; dirty-tree notices in seldon, 0 in the window |
| seldon SEL-114 (one promoted release per dispatcher process) | 12-03 06:08 | before: "21 changed results since 11-27" (H13). After: not yet measured; row 15 happened under it |
| squiddy SQ-177 (record-pass reads the pass) | 12-03 11:37 | uncommitted-ledger merge blocks: 3 before, 0 after in the window |
| seldon SEL-130 (the prior-art gate acts where a note is written) | 12-04 11:42 | before: four squiddy tasks held 28 h (H14). After: not yet measured |
| seldon SEL-142 (finished work waiting to land goes first) | 12-05 12:13 | not yet measured; the two longest not-landed waits after it (SEL-145, SEL-148) were red re-gates it does not reach |
| seldon SEL-149, SEL-153 (a held git index is waited for) | 12-05 20:21; 12-06 08:06 | dirty-tree notices: 46 in the window before 12-05 20:21, 0 after (6.4 h until his stop) |
| factory FAC-300, FAC-303 (the parts-gate test; redrive the blocked) | 12-05 20:17, 20:43 | red gates on that file after: 1 (at 20:29), then 0 |
| seldon SEL-147 (the merge gate imports the branch's own seldon) | 12-06 00:12 | red re-gate merge blocks (the register's class): 11 between its filing and its landing, 1 after landing in the window (SEL-148) |
| factory FAC-301, FAC-302, FAC-305 (the week's usage is written and kept) | 12-06 00:59 to 03:00 | the reading exists (44% at 12-06 13:26Z); nothing acts on it yet |
| factory FAC-312 (the merge gate runs what a change touched) | 12-06 12:59, after the window | not yet measured |

**What is left**, in the order that removes the most stopped hours first.
1. Red re-gates that are not the branch's fault: 26 merge blocks, and 120 of the 215 hours that finished work
   waited over an hour. Cause. (A redrive by hand, 53 in the window, is the bridge in use.)
2. Seldon's single saturated lane: 972 task-hours of waiting from filing to launch. Cause is load (61% of tokens
   are machine work); a second lane for read-only work is a bridge, and this task ran in one.
3. Filings: 55 open at the window's end (36 in seldon, 15 in squiddy), median age 56 h in seldon. Seldon SEL-152
   (rule on ten waiting filings) is blocked. Cause.
4. Merged work not completed: 287 hours over 7 tasks. Bridge so far (completions on a full gate of main).
5. The usage limit: 28 sessions lost, 120 hours to relaunch. The reading is kept; the hold on it is not built. Cause.
6. Factory's whole suite per check-in: 24.8 h. FAC-312 is the fix at the cause; not yet measured.
7. A seldon merge reaching every line in minutes: 38 releases. Cause not addressed.
8. Factory's store is still a tracked file in its tree; its cut-over has not run (factory FAC-313, seldon's
   answer on the cut-over, is open). It is the dirty path of row 2. Cause.
9. Nothing but him stops a line. Cause not addressed.

## 7a. The measurement inventory (ADDENDUM 01)

`evidence/s7a_inventory.py`, `evidence/s7a_weekly.py`. The standing measurements first.

| measurement | computed by | stored in | history | read by |
|---|---|---|---|---|
| every dispatcher act (launch, finish, gate, refusal, hold) | seldon | each repository's event store | kept, append-only (seldon's sealed to a git ref; the others tracked files) | every script below |
| gate runs: tier, seconds, failing files, per-test files | seldon | `gate_run` events; junit files in `logs/dispatch/` | events kept; junit files untracked and pruned | the tick, the session start, the plan page; none trends it |
| failure kinds by week, estimates against actuals | factory `lessons.py` | `state/lessons.json` | overwritten, untracked; weekly counts inside it are recomputed from the stores | the tick, `estimate.py`, the lessons page |
| failure classes, their fixes and causes | factory `failure_classes.py` | `state/failure_classes.json` | overwritten, untracked | the age watch, task authors' `Failure class:` lookups |
| how long waiting work has waited, and its thresholds | factory `age_watch.py` | `state/age_watch.json` | overwritten, untracked | no script names the file; the tick calls the module |
| the tick's passes | factory `coordinator_tick.py` | `state/tick_log.jsonl` | kept, 1,147 lines, untracked | the age watch, lessons |
| the week's usage; grants and spend | factory pages job; `bank.py`, `cost_manager.py` | `state/week_latest.json`; `bank/grants/<week>.yaml`, `state/cost_manager/remaining.json` | usage and remaining overwritten, untracked; grants tracked (81 commits) | no script names the usage file; squiddy's governor and the tick read the rest |
| squiddy's kit passes | squiddy `kitpass` | `kit/ledger/passes.jsonl` | kept, tracked (152 commits) | squiddy's gate record and check limits |
| configuration baseline; pages | factory `baseline.py`; `factory_pages.py` | `docs/baselines/FB-1.md`; `site/` | one baseline, tracked; pages regenerated, untracked | nothing runs the baseline on a schedule; he reads the pages |

**Before and after.** The lessons page holds a disposition and a recount for 43 of 59 failure kinds, computed
the same way before and after a stated date: falling 5, not falling 2, reopened 3, holding below a count 12, too
soon 5, never reopens 16 (accepted by design). The register holds 250 fix rows dated in the window: 235 with no
instance since, 15 with at least one, 214 with none before the fix (nothing to compare); it dates a fix at its
filing. Of section 7's 12 fixes, 5 can be given a before and an after from the stores, 4 a before only, 3 neither.

**Lineage of five reported numbers.**

| number, as reported | where it came from | recomputable from disk | what the trace took (not clocked) |
|---|---|---|---|
| "a median 7.2 h" wait in seldon (FCT-15) | `factory/docs/evidence/fac296/seldon_flow_measure.py` and `seldon_flow_numbers.md` | yes: script and stores present. This task's own count over the window is 8.3 to 8.4 h | one listing of the folder |
| "122.7 task-hours of waiting in 24 hours" (FCT-13) | `factory/scripts/fac200_slot_replay.py`, `docs/evidence/fac200/replay_before.md` | yes for the before; no after was written | one listing of the folder |
| "1,412 silent hours in 14 days, 921 ended by a person" (FCT-12) | `factory/scripts/silent_intervals.py count` | the script is there and takes `--now`; no `docs/evidence/fac163/` folder holds the run that gave the number, and the script has changed since (FAC-185, FAC-189, FAC-205), so the same value is not assured. Not re-run here | one listing; no folder found |
| "29 sessions died on it in an hour" (FCT-14) | no script stated | this task counts 28 `session_failed` finishes in the four repositories, 01:01 to 01:58Z; the 29th may be in a repository outside the four | a new script (`s1_stops.py` B) |

**Which reading the record supports.** Both, in layers. The stores are organized: every act is a dated,
task-keyed event, the same in all four repositories, and each number here was recomputed from them in minutes.
What is built on the stores is scattered: the derived state files are overwritten at each run and untracked, so
last week's value is gone unless a handoff quoted it; 489 per-task evidence folders hold one-time readings,
each with its own script and definition (three definitions of "wait" met in this task alone); and the numbers
he was told live in handoff prose, two of five with no source (the fifth, FCT-15's "five times high, 1.2M
against 244K", was not traced). No number is computed weekly and kept.

**Eight numbers, by ISO week**, the four together (week 49 ends at the window's end; they ran little before 48).
A ninth, hours from a fault's first occurrence to its fix landing, needs the register to date a fix at landing.

| number | W45 | W46 | W47 | W48 | W49 |
|---|---|---|---|---|---|
| N1 first-pass yield: finishes that merged, of all finishes | 79% of 24 | 76% of 17 | 80% of 5 | 88% of 307 | 87% of 776 |
| N2 median hours a finished, unmerged result waited for the next act | 11.7 (n=4) | 32.1 (n=4) | 347 (n=1) | 1.2 (n=35) | 2.2 (n=65) |
| N3 whole-suite gate hours per merged change | no record | no record | 0.25 | 0.05 | 0.12 (79.3 h) |
| N4 red whole-suite gates sharing a failing file with another task's red, of all | no record | no record | 0 of 1 | 4 of 30 | 19 of 321 |
| N5 share of tokens that changed a product | 70% of 4.9M | 49% of 5.0M | 0% of 1.8M | 25% of 57.0M | 21% of 124.1M |
| N6 tasks filed per task merged | 1.84 | 1.46 | 1.75 | 1.18 | 1.10 (740/674) |
| N7 median hours a fix task waited to launch | 342.5 (n=2) | 17.1 (n=1) | none | 4.2 (n=7) | 6.1 (n=137) |
| N8 median age in hours of filings closed; filings open at the week's end (55 by section 2's narrower rule) | 9.2; 3 | 7.7; 11 | 58.0; 10 | 23.2; 15 | 56.5; 56 |

**Published work for this step.** Held and read: Shewhart 1931 and 1939 (a controlled process can be predicted
within limits; assignable causes are found and removed; the control chart is itself an act of control) and W3C
PROV-DM and PROV-O 2013 (provenance as entities, activities and agents). The Library holds nothing on the other
fields a search should start from, each of which **requires verification**: goal-question-metric (Basili); the
four delivery metrics (Forsgren, Humble, Kim); run charts and Wheeler's charts; the fishbone diagram (Ishikawa).
Seldon's QC-002 reading cites no published source. What to fetch is in `wanted.md`.

## 8. What the published work already says

Only what a held copy supports; notes with page and quotation in `evidence/published_work_notes.md`, the
Library's answers in `evidence/library_find.txt` (154 queries). The five copies in `~/kg-archive/inbox/unmatched/`
are held as files and are in no graph, so the Library answers "not held" for them.

- **The whole suite for every change.** Memon and others 2017 (Google): it is "not cost effective to test each
  code commit individually"; of 5.5M affected tests only 63K ever failed, and tests far from the change in the
  dependency graph hardly ever break. Machalica and others 2019 (Facebook): selecting tests by what changed
  halves the cost while more than 99.9% of faulty changes are still reported. Herzig and others 2015
  (Microsoft): skip a test when running it costs more than missing it, with the safeguard that every test runs
  on every change at least once before shipping. Wang 2026: in Python, file-level selection is too conservative.
  This is factory's gate of section 4 and seldon's slices.
- **Selection is not free of risk.** Zhang and others 2014, Lam and others: selecting or reordering tests
  assumes the tests are independent, which often does not hold; an order-dependent test then fails for no
  change. Gligoric: selection done by hand is unsafe 74% of the time.
- **Keeping main green.** Ananthanarayanan and others 2019 (Uber): a submit queue guarantees a green main; with
  one queue at 30 minutes a change, the last change waits days, and small changes wait behind large ones. Juloori
  2025 (Uber) measured that wait and cut it. This is seldon's lane in section 2.
- **Flaky tests.** Luo and others 2014: 4.56% of test failures at Google were flaky; the top causes are async
  wait, concurrency and test order. Gruber and others 2021, in Python: order dependency causes 59%, test
  infrastructure another 28%; rerunning only mitigates. Berndt 2024 (SAP): timeouts are 70% of flaky failures.
  The post "Catch Flakes On Main" (2026): keep running the whole suite on main, because a failure there is a
  flake by definition, and keep the list. This is anti-pattern ten and the 19 shared reds. Nothing held
  recommends quarantine.
- **Stopping the line.** Sugimori and others 1977 (International Journal of Production Research): jidoka is to
  make the equipment or the operation stop whenever an abnormal or defective condition arises, and every worker
  has the right to stop the line; surplus inventory hides the causes of waste. The word andon is not in that
  paper; the one held page that describes the andon cord is secondary (Graban 2026). Ohno's book is catalogued
  with no copy: **requires verification**. Google's SRE workbook (held): an error-budget policy halts all
  changes when the budget is spent. The record's answer in section 3 is that no rule here stops anything.
- **Queues and bottlenecks.** Reinertsen 2011 (a held conference paper): queues grow steeply as use nears 100%,
  and small batches need a low cost per batch. Little 1961: the number in a system equals the arrival rate times
  the time in it. Zaharia and others 2010: response times suffer under first-in-first-out. Goldratt's Theory of
  Constraints is not held: **requires verification**. Schrage 1968, which seldon's code cites for serving the
  least remaining work first, is not held either (factory FAC-286 closed it as paywalled): **requires
  verification**.
- **After the incident.** Lunney 2017 (Google): action items left open mean accepting the same outage again;
  track items created against closed by day; the most urgent items stay open about as long as the least.

## 9. Proposed tasks

Not filed. Each is what, then the number that would show it worked.
1. A red at the merge gate whose failing file is also red on main, or in another task's gate inside 24 hours, is
   recorded as main's red and the kept branch is re-gated by code when that file next passes.
   Number: N4 (19 of 321) toward 0, and N2 with the 215 hours that finished work waited over an hour.
2. A named class of task, fixes for a failure class that has recurred, is ordered first in every repository, the
   class named once in configuration as the coordination lane is (not a per-task priority).
   Number: N7 for that class under 1 hour, and recurrences between filing and landing (24) toward 0.
3. The dispatcher holds new build launches in a repository when one failure class recurs a stated number of
   times in a stated time, and says so; the count comes from the register. Number: stops placed by the machine
   against stops placed by him (0 against 1), and recurrences after the threshold.
4. A not-landed finish that a check-in names gets an act or a named owner inside a stated time, and the time
   from first naming to the act is recorded. Number: that time; now minutes to name, and a median 5.2 h to the
   next act over the 31 waits longer than an hour.
5. No launch into a known limit: the dispatcher reads the week's usage file before launching and relaunches
   what a limit refused after the reset. Number: `session_failed` finishes in the hour after a limit, 28 to 0.
6. Seldon releases reach consumers in batches, at stated times, after each consumer's own gate has run on the
   candidate. Number: releases promoted a day (10) and consumer red gates inside 2 hours of one (7).
7. Factory's, squiddy's and critical-thinking-ai's event stores leave the working tree as seldon's did.
   Number: dirty-tree notices (46) and the record's share of commits on main (77% in factory).
8. One tracked, append-only weekly file holds N1 to N8, written by one script, and the register dates a fix at
   its landing. Number: weeks with all eight on file, and fixes with a before and an after at the landing date.

## Records that were missing, and steps not reached

- The stale MCP server episode: no record (timeline row 20, section 5).
- Hours a lane sat idle with ready work: an upper reading only (section 4).
- Refusal classes that began at a seldon merge: the stores do not record which release a pass ran (section 6).
- The 78 release roll-backs: counted, cause not read. Recurrence for 43 fix tasks naming no held class (section 2).
- Token readings for 31 launches (section 4); whether they are the 28 the usage limit ended was not checked.
- All nine steps and step 7a were reached; the scheduling works of factory FAC-286 were read through the Library.
