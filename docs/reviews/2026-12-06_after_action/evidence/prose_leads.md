# Prose leads: dated facts from the handoffs, three diagnosis RESULTs and the operator items (SEL-157)

Extraction only. Every row quotes or closely paraphrases the file named in its `source:`; nothing here is checked
against an event store. Times are kept as written; UTC is added in parentheses where the file gives EST (UTC-5), and
EST is added where the file gives Z. "not stated" means the files read do not say.

## Source keys (key = file basename; all line numbers are the Read tool's 1-indexed lines)

| key | file |
|---|---|
| H12 | `/Users/brock/GitHub/factory/handoffs/2026-12-02_FCT-12_the_factory_watches_its_own_waiting_work_the_review_loop_is_ended_at_the_trigger_and_what_holds_the_queue_is_ordering_not_slots.md` |
| H13 | `/Users/brock/GitHub/factory/handoffs/2026-12-03_FCT-13_three_repeat_blocks_were_traced_to_their_causes_and_the_fixes_landed_and_thursday_slows_the_plumbing_and_puts_the_tokens_into_the_book.md` |
| H14 | `/Users/brock/GitHub/factory/handoffs/2026-12-05_FCT-14_the_components_are_baselined_the_prior_art_gate_is_narrowed_the_book_has_three_drafts_queued_and_a_cleared_block_is_not_a_diagnosed_one.md` |
| H15 | `/Users/brock/GitHub/factory/handoffs/2026-12-06_FCT-15_factory_is_at_one_lane_on_his_word_the_library_is_named_and_its_door_built_the_dirty_tree_and_the_unread_usage_have_causes_and_seldon_is_where_the_work_waits.md` |
| R294 | `/Users/brock/GitHub/factory/cc_tasks/2026-12-05_FAC-294_the_cause_of_the_dirty_tree_of_2026_12_04_is_found_now_read_only_without_waiting_for_seldons_queue_RESULT.md` |
| R295 | `/Users/brock/GitHub/factory/cc_tasks/2026-12-05_FAC-295_why_the_weeks_usage_did_not_reach_him_or_the_coordinator_for_fourteen_hours_diagnosed_read_only_RESULT.md` |
| R296 | `/Users/brock/GitHub/factory/cc_tasks/2026-12-05_FAC-296_why_seldon_holds_forty_filings_behind_one_lane_and_two_merge_blocks_sat_seventeen_hours_diagnosed_read_only_with_the_line_stopped_if_the_finding_calls_for_it_RESULT.md` |
| A295 | `/Users/brock/GitHub/factory/cc_tasks/2026-12-05_FAC-295_..._ADDENDUM_01_the_reading_was_there_all_along_and_the_thread_did_not_take_it.md` (read in addition to the list given) |
| A296red | `/Users/brock/GitHub/factory/cc_tasks/2026-12-05_FAC-296_..._ADDENDUM_01_a_seldon_merge_turned_factorys_main_red.md` (read in addition) |
| A296ctai | `/Users/brock/GitHub/factory/cc_tasks/2026-12-05_FAC-296_..._ADDENDUM_01_what_ooda321_found_on_ctai078.md` (read in addition) |
| OP-arnold | `/Users/brock/GitHub/factory/for_operator/2026-12-02_arnolds_dispatcher_has_never_been_switched_on_so_its_three_waiting_filings_cannot_be_answered_by_the_factory.md` |
| OP-limit04 | `/Users/brock/GitHub/factory/for_operator/2026-12-04_ooda_day_limit_reached.md` |
| OP-sfv | `/Users/brock/GitHub/factory/for_operator/2026-12-04_sfv_paper_has_no_code_for_a_control_that_checks_a_stand_in_for_its_state.md` |
| OP-shelve | `/Users/brock/GitHub/factory/for_operator/2026-12-04_shelve_hazbrief_mcp_and_ai_readiness_kg.md` |
| OP-limit05 | `/Users/brock/GitHub/factory/for_operator/2026-12-05_ooda_day_limit_reached.md` |
| OPC-seldon | `/Users/brock/GitHub/seldon/for_operator/closed/2026-12-02_seldons_event_store_cut_over_needs_a_quiet_primary_run_these_lines.md` (seldon's `for_operator/` holds only `closed/`, with this one file) |
| OPC-ark | `/Users/brock/GitHub/factory/for_operator/closed/2026-12-02_ai_readiness_kgs_dispatch_has_been_stopped_ten_days_by_one_drifted_generated_file.md` (read in addition) |
| OPC-hb | `/Users/brock/GitHub/factory/for_operator/closed/2026-12-01_hazbriefs_public_readme_tells_judges_to_clone_your_private_repository.md` (read in addition) |

### What was and was not read line by line

- Read in full: H12; H14 lines 1-300 and 575-626; H15 lines 1-157 and 296-344; R294, R295, R296; the three addenda;
  all eight operator items.
- Not read line by line (generated "Files written" lists only): H13 lines 332-369; H14 lines 301-574; H15 lines
  158-295. H13 lines 1-331 and 370-436 were read.
- In each handoff only line 15 (the One line) and the Resume-line block are authored prose; "Graph changes" and
  "Open tasks" are generated lists of task titles. Rows that rest only on a generated title say "title only".

### Times the files give for each thread (for the parent's checks)

| thread | One line says | header "Session window" says | source |
|---|---|---|---|
| FCT-12 | 2026-12-01 12:11 EST to 2026-12-02 06:55 EST (17:11Z to 11:55Z) | 2026-12-01T17:06:44Z to 2026-12-02T11:43:40Z | H12:15; H12:7 |
| FCT-13 | 2026-12-02 07:54 EST to 2026-12-03 06:45 EST (12:54Z to 11:45Z) | 2026-12-02T11:43:41Z to 2026-12-03T11:43:09Z | H13:15; H13:7 |
| FCT-14 | 2026-12-03 06:50 EST to 2026-12-04 23:59 EST (11:50Z to 04:59Z 12-05) | 2026-12-03T11:43:10Z to 2026-12-05T04:36:45Z | H14:15; H14:7 |
| FCT-15 | 2026-12-04 23:37 EST to 2026-12-05 19:30 EST (04:37Z 12-05 to 00:30Z 12-06) | 2026-12-05T04:36:46Z to 2026-12-06T00:01:32Z | H15:15; H15:7 |

In all four, the One line's end time is later than the header window's end (as written in the files).

---

## 1. Stop episodes

Columns: id | repository | what stopped | began | noticed when and by whom/what | cause named when, and what | fix task
code + one line | fix filed when | fix landed when | hours stopped as stated | source

- **S01** | factory | queue stall, "a header-less return task read as exclusive" | not stated (inside FCT-12's window) | "three queue stalls were found by the thread and not by the factory"; minute not stated | cause as quoted; when named not stated | none named for the episode; H12:277 says seldon holds a filing from the thread, "a return task with no Exclusive line is read as exclusive", "with no answering task". Title only: FAC-252 "a return written by `seldon cc return` declares itself not exclusive, and filing 99960d24's three questions ..." created and closed in FCT-14's window (link to this episode not stated) | not stated | not stated | "4 hours" | source: H12:15; H12:277; H14:166; H14:167 (also the file name `FAC-163 ... ADDENDUM_02_four_hours_with_one_slot_idle_and_nothing_refused`, H12:137)
- **S02** | factory | queue stall, "waiters holding shared record files" | not stated | the thread, as S01 | as quoted; H12:275 adds "factory still declares shared record files in nearly every task" | none stated as this episode's fix; the same passage names FAC-179 (factory's append-only ledgers merge by union) "filed from DN-012 and FAC-168" | FAC-179 created (cc) in FCT-12's window | FAC-179 closed completed in FCT-13's window, minute not stated | "1.7 hours" | source: H12:15; H12:95; H12:275; H13:49
- **S03** | factory | queue stall, "a date-gated task first in line"; "factory sat idle from 07:03Z" | 07:03Z 2026-12-02 (02:03 EST) | the thread ("found by the thread and not by the factory"): "the thread's timer had ended and nothing read the pass log overnight"; "the thread's timers ended at 03:06Z" (22:06 EST 12-01); "FAC-172 ... merged at 07:00Z and did not raise the 4.6-hour stall" | in H12: FAC-173 "was withdrawn because its date-gated premise held the whole queue". In H13: "the 4.6-hour stall of 12-02 was diagnosed (DIAG-004) before its fix was built (FAC-185, FAC-189)" | FAC-185: the age watch reads a pass that launched nothing for a false premise, and a check-in's launch does not end an idle episode. FAC-189: a queue whose build work has not moved is found from the event store whatever a pass prints, and a premise waiting on a date reaches a check-in at first sight | both created in FCT-13's window (FAC-185 desktop, FAC-189 cc), minute not stated | both closed completed in FCT-13's window, minute not stated (FAC-189 has an addendum titled "round two lands the kept branch after the supervisor died at the merge") | "4.6 hours overnight" | source: H12:15; H12:124; H12:275; H12:277; H12:279; H13:15; H13:29; H13:45; H13:73; H13:96; H13:224
- **S04** | squiddy | REVIEW-006-F1 and F2 "merge-blocked again on an uncommitted kit/ledger/passes.jsonl"; they "were redriven and each passed every test and was then merge-blocked `uncommitted_changes: kit/ledger/passes.jsonl`" | not stated | not stated; DIAG-003 (`blocked:merge_blocked`) created by coordinator-tick in FCT-12's window | H12: "(the merge round's own kit pass writes the ledger in the worktree)". H13: traced "by Fable sessions": "squiddy's `record-pass` named as a check writing a ledger line after the session ends (three merge blocks; SQ-177 merged, SQ-172's work landed by SQ-172R)" | SQ-177 (no one-line given); SQ-172 "sizes the merge round's limit" | not stated | "their cause fixes landed overnight" (night of 12-02 to 12-03); SQ-177 "merged" | not stated ("three merge blocks") | source: H12:15; H12:122; H12:275; H13:15
- **S05** | squiddy | replays REVIEW-006-F1R and F2R "were recorded merged and had halted"; the coordinator "reported two halted squiddy replays as landed from their status lines, superseded their originals too early" | not stated | not stated | "both RESULTs opened HALTED"; "nothing owned the work when the replays halted" | REVIEW-006-F1R2 and F2R2, "next in squiddy's queue after SQ-177; each needs one kit pass of about 74 minutes" | not stated | not landed as of H13 ("the two review fixes still off main") | not stated | source: H13:15; H13:412; H13:420
- **S06** | seldon | SEL-076's work off main: "seldon landed ... SEL-076's work after 26 hours (SEL-090)" | not stated | not stated | not stated | SEL-090 (landed SEL-076's work) | not stated | inside FCT-12's window | "26 hours" | source: H12:15
- **S07** | factory | OODA-177 "is hard-stopped at its spend ceiling" (listed `[blocked]`) | not stated | not stated | spend ceiling | none; instruction "read its RESULT, file what it drafted, supersede it"; superseded (desktop) in FCT-13's window | n/a | n/a | not stated | source: H12:259; H12:277; H13:30
- **S08** | squiddy | SQ-169 (7.15M verdict task filed by seldon SEL-089) "is refused above_band" | not stated | "DIAG-002 is on it" (created by coordinator-tick) | not stated in the handoffs | not stated; DIAG-002 closed completed in FCT-13's window | not stated | not stated | not stated | source: H12:91; H12:277; H13:42
- **S09** | ai-readiness-kg | dispatcher launched nothing "since 2026-11-22": each morning's daily suite found one test red and wrote `.seldon/DISPATCH_STOP`; AR-003 (7.15M) "sits behind a stop file"; two factory filings "waited behind the stop for 112 and 149 hours" | 2026-11-22 | check-in OODA-200 (item dated 2026-12-02): "Nothing in the record had noticed the ten-day stop before this check-in" | in the item: generated brief `H_limits.md` prints a task's live state; "When that task was withdrawn, the committed file still said "proposed", and the byte-for-byte test went red with no code changed" | AR-004 (`ea3447d0`, 1.6M): fix the cause, regenerate the file, answer the two factory filings; "The stop keeps AR-004 from launching" | filed by OODA-200, minute not stated | "AR-004 ran and turned main green; the daily suite lifted the stop at 10:30Z on 2026-12-03" (05:30 EST) | "ten days" | source: OPC-ark:1; OPC-ark:14-23; H12:277; H13:15; H13:418
- **S10** | ai-readiness-kg | stop put back on the operator's word: "he wants the repository put aside, so put `.seldon/DISPATCH_STOP` back"; "its 7.15M verdict task withdrawn on his word that the repository is baselined" | his word 2026-12-02 21:34 EST (02:34Z 12-03) | operator | operator's decision | n/a | n/a | n/a | n/a | source: H13:15; H13:418; OPC-ark:1
- **S11** | critical-thinking-ai | "CTAI-058 (the pilot's lesson kit) was merge-blocked once and relaunched at 10:11Z; CTAI-060 is refused waits_on_unsatisfied" | block time not stated; relaunch 10:11Z 2026-12-02 (05:11 EST) | not stated | not stated | not stated | not stated | not stated | not stated | source: H12:277
- **S12** | factory | FAC-158: the coordinator "Told him FAC-158 was free to launch from "ready" in the task list; it waited four more hours as an exclusive task behind a long one" | not stated | not stated | exclusive task behind a long one | none named; FAC-158 superseded (desktop) | n/a | n/a | "four more hours" | source: H12:41; H12:279
- **S13** | factory | "exclusive tasks still hold the queue (the 11:42Z pass shows four tasks waiting "exclusive" on four others)" | reading of 11:42Z 2026-12-02 (06:42 EST) | the thread, from the pass log | in H13, traced "by Fable sessions": "the review and diagnosis templates marking tasks exclusive or claiming whole directories (122.7 task-hours of waiting in 24 hours ...)" | FAC-200: the tick's templates and the sessions that file stop marking tasks exclusive, and Touches names a task's own files | created (desktop) in FCT-13's window, minute not stated | "FAC-200 merged, and factory launched two tasks side by side at 11:38Z" 2026-12-03 (06:38 EST) | "122.7 task-hours of waiting in 24 hours" | source: H12:275; H13:15; H13:120; H13:150
- **S14** | every repository that imports seldon | repeat block: "every process importing seldon from the checkout seldon merges into (21 changed results since 11-27 ...)" | "since 11-27" | traced "by Fable sessions" in FCT-13 | as quoted | SEL-114, pinned releases | not stated | "merged and promoted its first release", overnight 12-02 to 12-03 | not stated | source: H13:15
- **S15** | hazbrief-mcp | the coordinator "Tried to file a task switching hazbrief's review off; the session's permission check refused it as switching off an oversight control" | not stated | n/a | n/a | "Do not retry; the trigger fix in FAC-166 is the answer" | n/a | n/a | n/a | source: H12:279
- **S16** | hazbrief-mcp | review chain not stopped: coordinator "Reported FAC-164's CLAUDE.md line as stopping hazbrief's review chain; the REVIEW session never reads factory's CLAUDE.md and filed two fix tasks an hour later" | not stated | "as he had predicted" | as quoted | FAC-166 (a fix starts no REVIEW; only blocker, major or test-shown findings become work) | created (desktop) in FCT-12's window | closed completed in FCT-12's window | not stated | source: H12:15; H12:32; H12:72; H12:279
- **S17** | factory | FAC-207 and FAC-209 "both blocked at about 11:36Z" 2026-12-03 (06:36 EST), "CAUSE NOT READ BY THIS THREAD" | about 11:36Z | the thread at 11:42Z | not read | none | n/a | both closed completed in FCT-14's window, minute not stated | not stated | source: H13:384; H13:385; H13:412; H14:58; H14:71
- **S18** | critical-thinking-ai | "CTAI-067 is merge-blocked on a red gate; CTAI-068 reproduced the red on main" | not stated | not stated | red on main, per CTAI-068 | "read its RESULT and land CTAI-067 by what it says, not by a redrive" | not stated | not stated | not stated | source: H13:412
- **S19** | five repositories | "Spend-ceiling hard stops (20 in five repositories, came back after FAC-148)", listed under "CAUSES WITH NO TASK YET, ALL IN SELDON" | not stated | not stated | not stated | none in H13 ("Each is a filing with no answering task"). In H15: "the spend ceiling is recorded as a measurement and not a stop (FAC-280, F-079; seldon's code still stops at 1.2 times until seldon answers)" | FAC-280 created (desktop) in FCT-15's window | FAC-280 closed completed in FCT-15's window; seldon's change not landed as of H15 | not stated | source: H13:414; H15:15; H15:72; H15:81
- **S20** | arnold | dispatcher never switched on (`seldon.yaml` line 78 `dispatch.enabled: false`); "every pass exits without launching anything"; three factory filings unanswered "(149 h)", "(112 h and 69 h)"; task `7420c207` "cannot launch while the switch is off" | "written that way when arnold was adopted" | "The factory's age watch raised all three today" (item dated 2026-12-02); check-in OODA-201 filed the answering task | switch never turned on | the operator's: a pasted `sed` line that sets `enabled: true` | 2026-12-02 | not landed: "his and unanswered" (H13), "The arnold inbox item is his and unanswered" (H14) | 149 h, 112 h, 69 h (filings waiting) | source: OP-arnold:4; OP-arnold:12-19; H13:418; H14:609
- **S21** | squiddy (and others) | prior-art gate: "one retroactive rule held four squiddy tasks for 28 hours". Operator item, "from the event stores as of 2026-12-04 04:00Z" (23:00 EST 12-03): "the prior-art gate 109.4 (8 tasks), the return 88.5 (7 tasks), the completion guard 13.3 (5 tasks)"; "held 20 tasks for about 211 task-hours"; cases dated 2026-12-03 | not stated | not stated | "one retroactive rule" | seldon SEL-130 and its addendum: "the prior-art gate was narrowed to where a note is written, with the look run by code at every filing for designs and fixes alike" | not stated | inside FCT-14's window, minute not stated | "28 hours"; 109.4 / 88.5 / 13.3 task-hours | source: H14:15; OP-sfv:4; OP-sfv:22-23
- **S22** | every dispatching repository | weekly usage limit: "the weekly limit landed at 20:01 EST on 12-04 [01:01Z 12-05], 29 sessions died on it in an hour and none resumed by itself, so the coordinator put 21 tasks back after the reset"; "29 dead sessions from 20:01 to 20:58 EST on 12-04 [01:01Z to 01:58Z 12-05], nine of them check-ins filed about each other's deaths" | 20:01 EST 12-04 | not stated who noticed | weekly limit | "OWED AND NOT FILED. A graceful stop at the weekly limit: the dispatcher reads the limit message, stops launching until the reset time it names, and resumes by itself ... it is a seldon change and he has not said go". R296 lists a seldon filing by name: `2026-12-05_filing_from_factory_a_launch_the_weekly_usage_limit_refuses_is_blocked_and_nothing_relaunches_it_at_the_reset.md` | file name dated 2026-12-05 | not landed as of H15 | not stated (R295: the provider's week "began 12-04 21:00 EST") | source: H14:15; H14:609; R296:99; R295:4
- **S23** | factory | "Eight dead check-ins (OODA-282 to 289) were left blocked on purpose" | created in FCT-14's window | n/a | R296 condition 4: check-ins "that never ran (9, the usage limit)" | all eight withdrawn (human) in FCT-15's window | n/a | n/a | not stated | source: H14:580-587; H14:609; H15:61-68; R296:77
- **S24** | factory | dirty tree: REVIEW-016's task file "left staged and uncommitted, a state nothing in seldon committed and every dispatcher pass refused the whole queue for"; "Eight tasks were refused over two passes, about 11 minutes" | 23:07:28 EST 2026-12-04 (04:07:28Z 12-05) | thread FCT-14, which "committed the file by hand (`3afd40a2`)" at 04:24:13Z (23:24:13 EST) and "reported it fixed with the cause unread, he called that wrong"; his words 23:31 EST (04:31Z 12-05): "We got these dirty trees that should have triggered an investigation" | FAC-294's first session "finished the diagnosis at 14:05 EST" 12-05 (19:05Z); "Two sessions reached it independently" (FAC-294 and seldon SEL-149). Cause: "two programs writing factory's git index in the same second"; the tick's filing had staged its file when "the dispatcher, committing its own launch record, held git's index lock; the filing's commit failed, its clean-up failed on the same lock, seldon registered the task anyway" | SEL-149: "a filing now waits up to 30 s for a held index, and one whose commit still fails registers nothing and removes its file". SEL-153 (dispatcher's record commits wait for a held index): "filed, not launched". FAC-298 (the tick keeps what seldon warned): filed, "should be superseded" | SEL-149 named in H14 (written by 23:59 EST 12-04); FAC-294 created (desktop) in FCT-15's window; FAC-298 filed by FAC-294's first session | "SEL-149 finished at 15:21 EST on 12-05 [20:21Z] and its release has been installed since 15:30 EST [20:30Z]"; SEL-153 and FAC-298 not landed | "The file was staged for 16 minutes 45 seconds (04:07:28Z to 04:24:13Z on 2026-12-05)"; "about 11 minutes" of refusals; "The factory was **not** stopped". H15: the coordinator "Waited fourteen hours for seldon's queue to reach the dirty-tree cause while factory had idle lanes" | source: R294:3-6; R294:8-11; R294:13-18; R294:30; R294:76-79; H14:15; H14:605; H14:613; H15:15; H15:127; H15:329
- **S25** | critical-thinking-ai | "CTAI-076 was hard-stopped at about 23:00 EST on 12-04 [04:00Z 12-05] and nobody read why" | about 23:00 EST 12-04 | not stated | not read | none | n/a | n/a | not stated | source: H14:607
- **S26** | cross-repository | "The return paperwork: four tasks and two days to complete work that was on main the whole time" | not stated | not stated | not stated | none; "he was asked whether a merged task should need any of it to count as done and has not answered" | n/a | n/a | "two days" | source: H14:609
- **S27** | factory | check-in day limit: "40 OODA task(s) were filed or attempted today against a limit of 40; 1 change(s) now wait, unread, until the day turns" | 2026-12-04T22:00:45Z (17:00:45 EST) | the tick, which filed the item | "The limit is the backstop against a filing loop" | operator may write `approved_max_per_day`; it is `null` in the file | n/a | n/a | until 00:00 UTC | source: OP-limit04:3-4; OP-limit04:15; OP-limit04:19; OP-limit04:21
- **S28** | factory | check-in day limit again: item says "2 change(s) now wait" at filing; H15: "the day's limit of 40 check-ins was reached at 15:33 EST [20:33Z] and nine changes wait for 19:00 EST [00:00Z 12-06]"; R296: "13 of the 40 never ran or never landed, the limit was reached at 20:33Z, and nothing is filed until 00:00Z. Nine changes wait." | 2026-12-05T20:33:19Z (15:33:19 EST) | the tick | R296 condition 4: the 40 "are spent by check-ins that never ran (9, the usage limit) or never landed (4, SEL-146's red)" | "None in factory (F-052): the causes are seldon's, already filed (`b274a116`, `d5747148`)" | not stated | not landed | 20:33Z to 00:00Z | source: OP-limit05:19; H15:325; R296:28-30; R296:77
- **S29** | factory | main red after a seldon merge: "a seldon merge (SEL-146) turned factory's main red from 13:15 to about 16:00 EST [18:15Z to about 21:00Z 12-05] and seven finished tasks were merge-blocked and then landed (FAC-300, FAC-303)". A296red: "SEL-146 merged into seldon's main at about 18:15Z and removed the `registration` parameter"; factory "imports seldon as an editable install"; `tests/test_fac279_parts_gate.py` "passes `registration=True` five times and now raises `TypeError`"; "Every factory merge since has been refused. At 15:00 EST [20:00Z] five finished tasks were `merge_blocked`: FAC-293 ... FAC-294 ... and three check-ins (OODA-321, 322, 323)" | about 18:15Z 12-05 (13:15 EST) | "The check-in OODA-322 found the cause within the hour and filed the repair, FAC-300" | within the hour, by OODA-322; cause as quoted | FAC-300: factory's Parts-gate test calls seldon's `parts_registration_refusal` without the parameter SEL-146 removed. FAC-303: the five tasks refused `regate_red` are redriven once FAC-300 has made main green | "within the hour" of 18:15Z; FAC-303's redrive of FAC-294 at 20:26Z (15:26 EST) | FAC-300's merge minute not stated (OODA-324 was "refused at 20:29Z on a gate that started two minutes before FAC-300 merged"); "The five behind SEL-146's red (and FAC-295) were ended by FAC-303's redrives and merged by 22:05Z" (17:05 EST). Mechanism "not removed: factory imports seldon live from seldon's main" | "from 13:15 to about 16:00 EST" | source: H15:15; H15:327; A296red:7-10; R296:23-25; R295:12-13; R295:143-145; R294:148
- **S30** | factory | OODA-324 "refused at 20:29Z [15:29 EST 12-05] on a gate that started two minutes before FAC-300 merged. It is still blocked" | 20:29Z 12-05 | FAC-296's session | as quoted | "a redrive ends it (in FAC-307, if still blocked)" | FAC-307 filed by FAC-296's session | not landed as of H15 (FAC-307 `[in_progress]`; OODA-324 listed `[accepted]`) | not stated | source: R296:24-25; H15:305; H15:308
- **S31** | critical-thinking-ai | CTAI-078 "refused `regate_red` at 01:03:51Z [12-05; 20:03:51 EST 12-04] because main was red at its base, not the branch. It sat 17 h 29 min" | 01:03:51Z 12-05 | "The tick saw it in seven minutes and filed check-in OODA-283 with it. OODA-283 died at launch on the usage limit [`dispatch_finished` at 01:16:15Z, `session_failed`, 5.1 s], and the tick never offered the block again"; "The age watch raised it at 16.87 h because its point to look for this kind is the kind's own slow history, 16.81 h" | OODA-321, "about 18:45Z" 12-05 (13:45 EST): gate `ea2ec96d` failed one test (`STALE: rebuild`); main's data dictionary was regenerated after the branch's base; "AD-034-R42 cannot fire in a project with no slices" | redrive by OODA-321 (`seldon dispatch redrive 897e50af --actor cc`). FAC-308: a change whose check-in ended without judging it is offered to the next check-in. seldon filing `3d50239c` (R42 never redrives in a project with no slices) | redrive "at 18:32Z" (R296) / "at about 18:35Z" (A296ctai); FAC-308 filed by FAC-296's session, 12-05 | CTAI-078 "merged at 19:34Z" (14:34 EST); FAC-308 `[proposed]` as of H15; seldon filing open | "17 h 29 min" | source: R296:13-18; R296:74-76; A296ctai:3; A296ctai:6-19; H15:309
- **S32** | factory | OODA-306 "refused `lane_wrote_outside` at 11:09Z [06:09 EST 12-05]: it is a return that seldon numbered `OODA-`, so it ran in the check-ins' lane. Its work has been on main since 12:09Z [07:09 EST] (FAC-282). It is still listed blocked 12 hours later because the tick's landing rule skips any task named `OODA-`" | 11:09Z 12-05 | FAC-296's session | FAC-296's RESULT, as quoted | FAC-307: OODA-306 is superseded by FAC-282, and OODA-324 and OODA-325 are each ended. seldon filing `ccb65b31` (a return takes the majority prefix) "already filed" | FAC-307 filed by FAC-296's session, 12-05 | not landed as of H15 ("running FAC-307") | "12 hours later" | source: R296:19-22; R296:78; H15:308; H15:325
- **S33** | factory | OODA-325, "another `OODA-`-numbered return, was refused at 22:58Z [17:58 EST 12-05] ... Its work is on its kept branch only"; H15: "merge-blocked `lane_wrote_outside` (a return numbered OODA- ran in the check-in lane)" | 22:58Z 12-05 | FAC-296's session | as S32 | "It goes to the 00:00Z check-in"; FAC-307 | 12-05 | not landed (`[blocked]` in H15) | not stated | source: R296:26-27; H15:306; H15:325
- **S34** | seldon | one lane where work waits: "Its one lane was busy 21.1 to 22.5 hours of every 24 from 11-30 on. A task waits a median 7.2 h for the lane, then runs 1.0 h, then a 42-minute full gate if it changes code"; "a closed filing took a median 31.6 h"; "the open count went from 13 to 36"; "The line was not stopped" | "from 11-30 on" | FAC-296, created (desktop) in FCT-15's window after his words of 13:25 EST 12-05 (18:25Z): "Why are you not firing up fable tasks on these issues to find root cause?" | FAC-296's RESULT, eight conditions | seldon filing `4da8d355` ("the measurement only"); recommended "at no cost and today: order seldon's queue with `seldon task precede`" | 12-05 | not landed | "a median 7.2 h" wait per task | source: R296:3-9; R296:32-37; R296:80; H15:15; H15:129; H15:323
- **S35** | seldon | "SEL-145 was refused at 17:28 EST [22:28Z 12-05] and SEL-147 is running"; R296: "The condition that would call for a real stop is a second shared red on a main within a day of the first; seldon's SEL-145 (refused 22:28Z) may be that, and SEL-147's gate will show it" | 22:28Z 12-05 | thread FCT-15 and FAC-296's session | not read ("READ SEL-145's refusal and SEL-147's gate first") | none | n/a | n/a | not stated | source: H15:325; R296:8-9; R296:39
- **S36** | factory, critical-thinking-ai | operator's slowdown: "on his word of 15:20 EST [20:20Z 12-05] factory runs one build task at a time (FAC-304, F-080; the lane count is his hold)"; his words "15:20 EST, as corrected 15:22: "Pause and examine the whole queue. No more parallel. Slow it all down and get the fixes in ..."" | 15:20 EST 12-05 | the operator | operator's decision | FAC-304: factory runs one task at a time, on his word, until the collisions are understood and the fixes are in | created (desktop) in FCT-15's window | closed completed in FCT-15's window | standing as of H15 | source: H15:15; H15:142; H15:152; H15:323; H15:325; R296:7-8
- **S37** | factory (the coordinator's thread) | week's usage unread: the thread "Reported the week's usage as "not checked" seven times"; R295: "Tracking was not broken, it was unread"; "In the fourteen hours the thread reported "not checked", 135 readings from the provider sat in 71 session logs" | not stated | the operator, 13:44 EST 12-05 (18:44Z): "This is stupid! The calls got the percent ..."; the thread then found the reading "in six minutes, with the file connector alone" (addendum authored 14:05 EST, 19:05Z) | FAC-295's first session "finished the diagnosis at 14:54 EST" (19:54Z); cause: "the number lives at the bottom of a 172 KB page and behind scripts that need a shell. The session start never read it, the check-in has no line for it, the handoff form has no field for it"; "the thread treated a missing number as a status to report, seven times" | FAC-301 (the week's use is one small file the pages' job writes every build); FAC-302 (the bank holds his reading, his reset and his use-by time); FAC-305 (the bank's reader keeps the event's own time and every share) | 12-05, by FAC-295's two sessions | "The fixes, filed and not built"; all three `[proposed]` in H15 | "fourteen hours" | source: R295:1; R295:12; R295:16-22; R295:118-136; A295:3-17; H15:15; H15:312-314; H15:329
- **S38** | factory | redrive did not land finished work: FAC-294's first-session merge "was blocked by an unrelated red on main and the redrive started a new session instead of landing the branch"; "the redrive of this task (FAC-303, 20:26Z) did not land the kept branch. The dispatcher launched a fresh session at 20:51Z [15:51 EST] with nothing in its prompt about the finished work"; "FAC-303 redrove five other tasks the same way". FAC-295: "The redrive's prompt said nothing of the finished work" | 20:26Z 12-05 (15:26 EST) | the two second sessions | "already filed in seldon (`cc_tasks/2026-12-04_filing_from_factory_a_redrive_of_a_merge_blocked_task_launches_a_fresh.md`)" | that filing only | file name dated 2026-12-04 | "whether it has been answered was not read" | not stated ("would have repeated about 330k tokens of diagnosis") | source: R294:30-32; R294:148-156; R295:146-148
- **S39** | factory | other dirty trees: "23 refusals on the event store and 10 on the grants file, two other causes, each with a filing open in factory (`000205ed`, `43fd9c4a`)"; title only: "Filing from seldon: the tick's bank write was read by a dispatcher pass before its commit, and ten tasks were refused..." | not stated | read by SEL-149 | "two other causes" | the two open filings | `000205ed` dated 2026-12-01 (file name, H12:180); `43fd9c4a` created in FCT-15's window | not landed (both `[proposed]` in H15) | not stated | source: R294:67-68; H15:131; H15:302-303
- **S40** | factory | "factory's dispatcher has made no pass since 22:59Z [17:59 EST 12-05], while this task holds its lane" | 22:59Z 12-05 | FAC-296's session | the one lane held by the running task | none | n/a | n/a | not stated | source: R296:43-44
- **S41** | the coordinator's thread | fetching not done: FCT-14 "Said it would keep fetching through the day and did nothing, because a thread acts only when a message or a scheduled read wakes it"; FCT-15 "Fetching: nothing was fetched" | not stated | not stated | as quoted | none ("schedule each read with send_later or do not promise it") | n/a | n/a | not stated | source: H14:613; H15:327; H15:329
- **S42** | factory | "Workers are still frozen; the condition is met on its face; lifting it is his" | not stated | not stated | not stated | none | n/a | n/a | not stated | source: H15:327
- **S43** | seldon | event-store cut-over (SEL-103 Part B) could not be run by a dispatched session: "while it runs, it is itself the session in flight and the dispatcher holds the pass lease for it, and Claude Code refuses its git in the primary checkout"; put to the operator in an item dated 2026-12-02 | 2026-12-02 | n/a | as quoted | FAC-198: a step that needs a quiet primary is run by code in a drained window | created (cc) in FCT-13's window | "Closed by the factory, 2026-12-03T04:53:41Z [23:53:41 EST 12-02]: run by scripts/quiet_window.py (FAC-198) without him" | not stated | source: OPC-seldon:1; OPC-seldon:9-12; H13:108; H13:131
- **S44** | factory, critical-thinking-ai, hazbrief-mcp, squiddy | shared reds not diagnosed: "The causes of three other shared reds (factory `test_fac72.py`, critical-thinking-ai `test_review003f1_ctai009.py`, hazbrief-mcp `test_hb154_shell.py`); squiddy records no gate runs, so its reds cannot be counted"; "10 of 34 full gates did not pass"; "seven red gates" | not stated | FAC-296's session | "not checked" | none | n/a | n/a | not stated | source: R296:36; R296:39-41; R296:79
- **S45** | ai-readiness-kg, hazbrief-mcp | dispatchers stopped on the operator's words: "hazbrief-mcp and ai-readiness-kg are stopped on his words"; "Each already has its dispatcher stopped"; ai-readiness-kg also has "one task blocked by an HTTP 429 (the executive summary v4), and a ground gate red since 2026-10-24" | hazbrief-mcp "last task launched 2026-12-02"; ai-readiness-kg "last task launched 2026-12-03" | n/a | operator's decision | FAC-259 (a shelved state for finished products); shelving itself waits on his word | created (desktop) in FCT-14's window | FAC-259 closed completed in FCT-14's window; shelving not done ("Until you say, both stay as they are") | n/a | source: H14:15; H14:205; H14:210; OP-shelve:4; OP-shelve:18-23
- **S46** | (title only) | red merge gates and blocks that appear only as task titles: FAC-194 "the red in FAC-181's merge gate is reproduced on main's base and on its branch" (H13:76); FAC-224 "the two extract-driver tests that went red in OODA-228's merge gate" (H14:40); FAC-230 "a pytest temp root that vanishes mid-run" (H14:78); FAC-249 "OODA-249's red merge gate is reproduced: what sent SIGTERM to `test_fac127`'s inner pytest" (H14:157); FAC-255 "the quiet-window SIGKILL test that went red in OODA-255's merge gate" (H14:183); FAC-277 "the README names scripts/fac274_replay.py, so main's gate is green again and OODA-300 can land" (H15:44); DIAG-007 and FAC-206 addenda "the block was main's header edit" (H13:293; H13:312) | not stated for any | source: as given per item
- **S47** | (title only) | kinds of waiting work the tick or the thread opened a read-only diagnosis for: DIAG-001 `blocked:parked: red twice` (H12:68); DIAG-002 `refused:above_band` (H12:91); DIAG-003 `blocked:merge_blocked` (H12:122); DIAG-004 the 4.6-hour stall, created by desktop (H13:37); DIAG-005 `blocked:merge_blocked:regate_red` (H13:113); DIAG-006 `not_landed:uncommitted_changes` (H13:116); DIAG-007 `idle_slot:overlap` (H13:118); DIAG-008 `blocked:return_unfiled` (H14:92); DIAG-009 `refused:governing_unverified` (H14:93); DIAG-010 `kind:check_unrunnable:bad_option` (H14:94); DIAG-011 `kind:merge_blocked:ungated` (H14:95); DIAG-012 `refused:waits_on_unsatisfied` (H14:254); DIAG-013 `kind:return_unfiled` (H14:255); DIAG-014 `kind:session_stop:disk_ceiling` (H14:256); DIAG-015 `paths:factory:scripts/age_watch.py` (H14:257) | source: as given per item

### Looked for and not found in the files read

- The operator's stop of 2026-12-05 21:42 EST (02:42Z 12-06): no mention. H15's header window ends 2026-12-06T00:01:32Z
  (19:01:32 EST 12-05) and its One line ends at 19:30 EST (H15:7; H15:15).
- A stale MCP server refusing calls: no mention. The only "MCP server" text is FAC-297, the Library's MCP server
  (H15:130; H15:325).
- Returns filed into a stopped repository: not in those words. Nearest: filings waiting behind ai-readiness-kg's stop
  (S09) and behind arnold's switched-off dispatcher (S20).
- Lease waits: none. The only lease text is the pass lease in OPC-seldon:9-12 (S43).
- Sleep: none as an episode. Only FAC-201's title, "... a dispatcher is judged by its last write and sleep is not
  waiting" (H13:125; H13:301).

---

## 2. "WHAT FCT-n GOT WRONG"

### FCT-12 (source: H12:279)

1. "Opened with a folder request because the handoff said to, was refused, and told him he could add a folder: the complaint he has repeated in every thread."
2. "Told him FAC-158 was free to launch from "ready" in the task list; it waited four more hours as an exclusive task behind a long one."
3. "Read "personality" as writing style; he meant expertise, and he is the one author voice."
4. "Filed five factory tasks in a day, two off the critical path (FAC-168, FAC-171), into a queue that runs one at a time."
5. "Reported FAC-164's CLAUDE.md line as stopping hazbrief's review chain; the REVIEW session never reads factory's CLAUDE.md and filed two fix tasks an hour later, as he had predicted."
6. "Tried to file a task switching hazbrief's review off; the session's permission check refused it as switching off an oversight control. Do not retry; the trigger fix in FAC-166 is the answer."
7. "Said the 07:00 report would be the next news while factory sat idle from 07:03Z: the thread's timer had ended and nothing read the pass log overnight."

### FCT-13 (source: H13:420)

1. "Filed a patch for the age watch from where the symptom showed; he asked whether it was a kludge and it was."
2. "Wrote a filing to seldon for a diagnosed fault and waited; a filing is a report nobody owns. A diagnosed cause gets a task at the front of the right queue."
3. "Reported squiddy's two replays as landed from "completed"; both RESULTs opened HALTED. Read the RESULT's first line."
4. "Superseded the two blocked originals when their replays were registered, not when the work was on main, so nothing owned the work when the replays halted."
5. "Listed four checks as "not done" in a report when each was one read."
6. "Proposed a refusal as the control for fixes without analysis; he ruled refusals out."
7. "Launched a diagnosis through the dispatcher at Fable high effort after he asked for medium, because seldon's registry has no Fable role at medium; a session started from the thread runs at the effort he names."
8. "Used ordering edges nine times to move work to the front of a queue; each was needed because of exclusive marks FAC-200 has now removed, and none should be needed today."

### FCT-14 (source: H14:613)

1. "Cleared a block by hand and reported it fixed without reading its cause; a cleared block is not a diagnosed one, and he should not have to say so."
2. "Asked him whether to use the browser and whether drafting could start; both were answered by standing rules."
3. "Said it would keep fetching through the day and did nothing, because a thread acts only when a message or a scheduled read wakes it; schedule the read or do not promise the work."
4. "Told him he had a yardstick of 10 to 14 changes a day when he was illustrating; his analogies are not claims."
5. "Told him the prior-art look covers designs and not fixes as if that were his rule; it was the system's drift."
6. "Argued against the erratum mechanism (SEL-123) after it had already been built, from state three hours old; read state before analysing it."
7. "Filed three tasks on one plan item and had two refused; one plan item is one task."
8. "Reported counts and states it had not re-read as if current; say what was not checked."

### FCT-15 (source: H15:329)

1. "Reported the week's usage as "not checked" seven times; a missing number is work."
2. "Waited fourteen hours for seldon's queue to reach the dirty-tree cause while factory had idle lanes; a root cause is a Fable task filed now (`**Model:** claude-fable-5-2`; the alias `fable` is refused)."
3. "Put one ordering edge in seldon without reading how it picks its next task; it delayed one task and moved none."
4. "Deferred reading two merge blocks at three reads in a row."
5. "Relayed the name Biblioteca to him as settled; it was his joke."
6. "Reported the DTIC page as an outage."
7. "Hand estimates ran five times high (1.2M against 244K); take the figure registration prints."
8. "Filed a task to open a second lane for the book hours before he said no more parallel; it is withdrawn."
9. "A thread acts only when woken: schedule each read with send_later or do not promise it."

The same One lines also say, of the coordinator: FCT-13 "reported two halted squiddy replays as landed from their
status lines, superseded their originals too early, and filed a patch and a filing where a diagnosis and a task were
owed" (H13:15); FCT-14 "cleared a dirty tree that refused eight factory tasks by hand and reported it fixed with the
cause unread, he called that wrong" (H14:15). R296 has its own section "One thing this session did that it should not
have" (R296:83-92; see O30).

---

## 3. Ordering mechanisms used or misused

One line each: mechanism | what was done, by whom | what happened | source.

- **O01** | Exclusive (missing header) | a return task with no `Exclusive` line was read by seldon as exclusive | a 4-hour stall, found by the thread; filed to seldon by the thread, "with no answering task" as of H12 | source: H12:15; H12:277
- **O02** | Exclusive | FAC-158 was reported free to launch from "ready"; it was an exclusive task behind a long one | "waited four more hours" | source: H12:279
- **O03** | Exclusive / shared files | "factory still declares shared record files in nearly every task and exclusive tasks still hold the queue (the 11:42Z pass shows four tasks waiting "exclusive" on four others)" | waiters held; "waiters holding shared record files, 1.7 hours" | source: H12:15; H12:275
- **O04** | date-gated premise (wait on a date) | FAC-173 (the recount fourteen days after the age watch) was filed with a date-gated premise and stood first in line | held the whole queue 4.6 hours overnight; "withdrawn because its date-gated premise held the whole queue; file it again on or after 2026-12-16 as FAC-173R" | source: H12:15; H12:124; H12:277
- **O05** | deferral / waiting premise | the thread's three filings into seldon: "a return task with no Exclusive line is read as exclusive; a deferral is visible only in the log; a waiting premise stops the pass" | "Seldon holds three filings from this thread with no answering task" | source: H12:277
- **O06** | queue of one | the coordinator "Filed five factory tasks in a day, two off the critical path (FAC-168, FAC-171), into a queue that runs one at a time" | listed as a mistake | source: H12:279
- **O07** | redrive | squiddy's REVIEW-006-F1 and F2 "were redriven and each passed every test and was then merge-blocked" | instruction: "Do not redrive them again until the cause is fixed" | source: H12:275
- **O08** | stop file | ai-readiness-kg's AR-003 "sits behind a stop file"; the daily suite writes `.seldon/DISPATCH_STOP` on each red run | nothing launched from 2026-11-22; the fix task could not launch under the stop | source: H12:277; OPC-ark:14-16; OPC-ark:21-23
- **O09** | stop file, lifted by hand (recipe) and ordering | the item's recipe: `mv ~/GitHub/ai-readiness-kg/.seldon/DISPATCH_STOP ~/GitHub/ai-readiness-kg/.seldon/DISPATCH_STOP.held-2026-12-02`; "The dispatcher then launches AR-004 first (it is ordered ahead of AR-003)" | AR-004 ran and turned main green; "the daily suite lifted the stop at 10:30Z on 2026-12-03, and the stop was put back on that word" | source: OPC-ark:1; OPC-ark:5; H13:418
- **O10** | waits_on | critical-thinking-ai "CTAI-060 is refused waits_on_unsatisfied" | outcome not stated | source: H12:277
- **O11** | supersede | "OODA-177 is hard-stopped at its spend ceiling: read its RESULT, file what it drafted, supersede it" | superseded (desktop) in FCT-13's window | source: H12:277; H13:30
- **O12** | Exclusive, Touches (templates) | "the review and diagnosis templates marking tasks exclusive or claiming whole directories" | "122.7 task-hours of waiting in 24 hours; FAC-200 merged, and factory launched two tasks side by side at 11:38Z" | source: H13:15
- **O13** | ordering edges (precede) | the coordinator "Used ordering edges nine times to move work to the front of a queue" | "each was needed because of exclusive marks FAC-200 has now removed, and none should be needed today" | source: H13:420
- **O14** | supersede | the coordinator "Superseded the two blocked originals when their replays were registered, not when the work was on main" | "nothing owned the work when the replays halted" | source: H13:15; H13:420
- **O15** | redrive | critical-thinking-ai CTAI-067 merge-blocked on a red gate that CTAI-068 reproduced on main | instruction: "land CTAI-067 by what it says, not by a redrive" | source: H13:412
- **O16** | Exclusive / date gate reserving the queue | listed as a cause with no task yet: "a waiting exclusive or date-gated task reserving the queue behind it (DIAG-004's filing)"; and "a red merge gate retried without being classed (DIAG-001, DIAG-005)" | "Each is a filing with no answering task" | source: H13:414
- **O17** | Exclusive (what to check) | "open factory tasks that still carry `Exclusive: yes`" named as what would show FAC-200 did not hold | not stated | source: H13:410
- **O18** | one at a time (by instruction) | Thursday's order: "File no new change to seldon, squiddy's kit or factory's tick today unless a diagnosis with a record behind it names it, and then one at a time, each landed and read before the next" | not stated | source: H13:408
- **O19** | stop file put back | "he wants the repository put aside, so put `.seldon/DISPATCH_STOP` back with a line saying so" (ai-readiness-kg) | put back "on his word of 2026-12-02 21:34 EST" | source: H13:418; OPC-ark:1
- **O20** | stop file, pass lease (recipe) | seldon's cut-over recipe: `touch .seldon/DISPATCH_STOP` ... `rm .seldon/DISPATCH_STOP`; "go on only when it shows no task in flight and no held lease"; a dispatched session cannot do it because "the dispatcher holds the pass lease for it" | run instead by `scripts/quiet_window.py` (FAC-198) at 2026-12-03T04:53:41Z "without him" | source: OPC-seldon:1; OPC-seldon:9-12; OPC-seldon:17-25
- **O21** | dispatch enabled switch | arnold's `dispatch.enabled: false` was never set true | "every pass exits without launching anything"; three filings waited 149 h, 112 h, 69 h | source: OP-arnold:12-19
- **O22** | blocked, left on purpose; then withdrawn | "Eight dead check-ins (OODA-282 to 289) were left blocked on purpose" | all eight withdrawn (human) in FCT-15's window | source: H14:609; H15:61-68
- **O23** | tasks put back by hand | after the weekly limit, "none resumed by itself, so the coordinator put 21 tasks back after the reset" | not stated | source: H14:15
- **O24** | one plan item, one task | the coordinator "Filed three tasks on one plan item and had two refused" | two refused | source: H14:613
- **O25** | stop (dispatcher stopped / shelved) | "hazbrief-mcp and ai-readiness-kg are stopped on his words"; "Each already has its dispatcher stopped" | shelving waits on his word | source: H14:15; OP-shelve:4
- **O26** | lanes | "on his word of 15:20 EST factory runs one build task at a time (FAC-304, F-080; the lane count is his hold)"; "factory: one build lane, check-ins beside it"; "critical-thinking-ai: one lane" | standing as of H15 | source: H15:15; H15:325
- **O27** | lanes | the coordinator "Filed a task to open a second lane for the book hours before he said no more parallel" | "it is withdrawn" | source: H15:329
- **O28** | ordering edge (precede), **the misuse H15 names** | "Put one ordering edge in seldon without reading how it picks its next task; it delayed one task and moved none." | as quoted | source: H15:329
- **O29** | ordering edges (precede) | "Three ordering edges FCT-15 put in seldon ahead of SEL-145, 147 and 148 for SEL-149 are spent; remove them if they still show." | as quoted; whether they still show is not stated (H15:15 says "seldon SEL-149 completed") | source: H15:327; H15:15
- **O30** | `Lands:` (misread at registration) | FAC-296's session: "FAC-307's Why section quotes FAC-282's header as `**Lands:** 753f4061`. seldon read that quoted text as FAC-307's own header at registration and wrote one `lands` edge from FAC-307 to OODA-306 ("it launches first, AD-034 ADDENDUM 30"). FAC-307 lands nothing; the edge is wrong." | "FAC-307 goes to the front of factory's queue, ahead of FAC-298, for one small session and one gate. It was not undone: ... no command known to this session removes the edge" | source: R296:83-92
- **O31** | the stop (`scripts/factory_stop.py stop`) | FAC-296 was told to stop the line if the finding called for it; "`scripts/factory_stop.py stop` puts a stop file in every repository that has a dispatcher. That halts seldon's dispatcher, where every one of those fixes runs, and factory's check-ins" | "Not stopped"; "no stop exists that holds only factory's build tasks"; H15: "the line was not stopped because the only stop halts the repair too" | source: R296:3-9; R296:81; H15:15
- **O32** | automatic redrive (AD-034-R42) | seldon's redrive of a `regate_red` "cannot fire in a repository with no gate slices"; `scheduled_due` "returns None unless slices are declared" | CTAI-078 sat 17 h 29 min until a check-in redrove it by hand | source: R296:16-18; R296:75; A296ctai:13-19
- **O33** | redrive (by a check-in) | OODA-321 ran `seldon dispatch redrive 897e50af --actor cc` in critical-thinking-ai "at about 18:35Z: blocked -> accepted"; "do not redrive it again" | CTAI-078 "merged at 19:34Z" | source: A296ctai:6-7; R296:18
- **O34** | redrive (FAC-303) | FAC-303 redrove the tasks blocked behind SEL-146's red; "the redrive started a new session instead of landing the branch"; "The dispatcher launched a fresh session at 20:51Z with nothing in its prompt about the finished work"; "FAC-303 redrove five other tasks the same way" | the tasks "merged by 22:05Z"; FAC-294 and FAC-295 each ran a second session | source: R294:30-32; R294:148-153; R295:146-148; R296:23
- **O35** | lane (check-in lane) / return numbering | "a return that seldon numbered `OODA-`, so it ran in the check-ins' lane" (OODA-306, then OODA-325; R296 also names OODA-318) | refused `lane_wrote_outside`; "the tick's landing rule skips any task named `OODA-`", so OODA-306 stayed listed blocked 12 hours after its work was on main | source: R296:19-22; R296:26-27; R296:78; H15:325
- **O36** | supersede (as the ending act) | "One act ends it, a supersede by FAC-282. Filed as FAC-307"; "until seldon answers, the task that lands such a return runs the supersede as its own last step" | FAC-307 running as of H15 | source: R296:21-22; R296:78; H15:325
- **O37** | `After:` and precedes | FAC-305 "is ordered after FAC-301 (`After:`; one precedes edge written)"; "All three name `scripts/factory_pages.py`, so the dispatcher runs them one after the other" | not launched as of H15 | source: R295:128-134
- **O38** | `seldon task precede` (recommended) | FAC-296: "factory, at no cost and today: order seldon's queue with `seldon task precede` so the fixes for conditions 2, 5 and 6 go first once each has a task" | recommended, not stated as done | source: R296:80
- **O39** | the one line (order set by the thread) | FAC-294's second session: "I did not supersede it [FAC-298]: it sits in the one line FCT-15 ordered at 15:35 EST [20:35Z] and moving it is the check-in's"; H15 gives the order "running FAC-307 ...; then in order FAC-298 ..., FAC-301 ..., FAC-302 and FAC-305 ..., FAC-297 ..., FAC-299 ..., FAC-306, FAC-308" | standing as of H15 | source: R294:65-66; H15:325
- **O40** | waiting on seldon's queue | the coordinator "Waited fourteen hours for seldon's queue to reach the dirty-tree cause while factory had idle lanes" | H15: "a root cause is a Fable task filed now"; FAC-294 was created (desktop) in FCT-15's window and its first session "finished the diagnosis at 14:05 EST" | source: H15:329; H15:127; R294:30
- **O41** | day limit of check-ins | the tick stops filing check-ins at 40 a UTC day; `approved_max_per_day` is the operator's raise and was `null` both days | 12-04: 1 change waited from 22:00:45Z; 12-05: limit reached 20:33Z, "Nine changes wait" until 00:00Z | source: OP-limit04:15; OP-limit04:19; OP-limit05:15; OP-limit05:19; R296:28-30
- **O42** | delivery of a block to a check-in | "a change counts as delivered when a check-in is filed with it", so a check-in that dies at launch takes its changes with it | CTAI-078's block was never offered again; FAC-308 filed | source: R296:15-16; R296:74
- **O43** | (title only) mechanisms that appear only as task titles: FAC-213 "a task's concurrency header is read by code when it is filed" (H13:158); FAC-214 "an idle slot behind a running task that writes the same named file is serial work" (H13:159); FAC-192 "a plan item can wait on a date that code settles" (H13:65); FAC-264 "a task whose premise waits gives its slot to the next task" (H14:250); FAC-256 and FAC-257, waits on another repository's open task (H14:189; H14:196); FAC-268 "the check-in lifts a wait" (H14:260); FAC-265 "a second open task naming the same kept branch or the same superseded task is r..." (H14:251); FAC-252 "a return written by `seldon cc return` declares itself not exclusive" (H14:166); OODA-309 "finished work waiting to land goes first, a replay says what it lands" (H15:76); FAC-283 "factory applies SEL-142: ... a replay says what it lands" (H15:85) | source: as given per item

Not found in the files read: the andon or `seldon dispatch stop` by name; `wait-on` as a command name ("waits_on_unsatisfied"
is the only form, O10 and S47); a block "held by the coordinator" in those words.

---

## 4. Numbers reported to the operator (FCT-12 to FCT-15 handoffs)

| # | number, as written | what it measures | source the handoff names | source |
|---|---|---|---|---|
| N01 | "22 to 23 per cent at 11:38Z against a line of about 22" | the week's allowance used, 2026-12-02 11:38Z (06:38 EST) | no source stated | H12:15 |
| N02 | "1,412 silent hours in 14 days, 921 ended by a person or thread" | hours work waited with nothing acting on it, and how many were ended by a person or thread | FAC-163, DN-015, F-063 | H12:15 |
| N03 | "29.5M tokens in four days" | spend of the review chain, "measured as a loop in every repository" | FAC-166, DN-016, F-064 | H12:15 |
| N04 | "after 26 hours" | time before SEL-076's work landed | SEL-090 | H12:15 |
| N05 | "4 hours", "1.7 hours", "4.6 hours overnight" | three queue stalls found by the thread | no script stated | H12:15 |
| N06 | "0.55M a note"; "SQ-169 (7.15M)"; "AR-003 (7.15M)" | size of the verdict tasks seldon filed | seldon SEL-089 | H12:277 |
| N07 | "66 per cent at 06:42 EST with about 38 hours to the Friday 21:00 reset" | allowance used, 2026-12-03 06:42 EST (11:42Z) | no source stated | H13:15 |
| N08 | "39 of 43" | single fixes that state a cause | "a count across every repository"; scripts in `docs/evidence/fac195/count/` and `~/kg-archive/fct13_fix_before_cause_count/` (FAC-195) | H13:15; H13:410 |
| N09 | "16 fixes in 11 weeks" | fixes to seldon's event store before the class was named | the same count (FAC-195) | H13:15 |
| N10 | "21 changed results since 11-27" | results changed because processes import seldon from the checkout it merges into | SEL-114 | H13:15 |
| N11 | "122.7 task-hours of waiting in 24 hours" | waiting caused by templates marking tasks exclusive or claiming whole directories | FAC-200; `scripts/fac200_slot_replay.py`, `docs/evidence/fac200/replay_before.md` | H13:15; H13:410 |
| N12 | "three merge blocks" | squiddy merges blocked by the `record-pass` ledger line | SQ-177 | H13:15 |
| N13 | "20 in five repositories" | spend-ceiling hard stops, "came back after FAC-148" | no source stated | H13:414 |
| N14 | "one kit pass of about 74 minutes" | length of a squiddy kit pass | no source stated | H13:412 |
| N15 | "nine times" | ordering edges the coordinator used to move work to the front | no source stated | H13:420 |
| N16 | "four squiddy tasks for 28 hours" | tasks held by one retroactive prior-art rule | seldon SEL-130 and its addendum | H14:15 |
| N17 | "at 20:01 EST on 12-04, 29 sessions died on it in an hour"; "21 tasks" put back; "nine of them check-ins" | the weekly limit's landing and what it killed | "evidence is 29 dead sessions from 20:01 to 20:58 EST on 12-04"; no script stated | H14:15; H14:609 |
| N18 | "eight factory tasks" | tasks refused by the dirty tree of 12-04 | cause to be confirmed by seldon SEL-149 | H14:15 |
| N19 | "8 per cent left at 06:37 EST on 12-04" | his own reading of the week (11:37Z); "is not in the bank" | his reading | H14:609 |
| N20 | "four tasks and two days" | the return paperwork to complete work already on main | no source stated | H14:609 |
| N21 | "32 per cent at 18:46 EST, 1.04 per cent an hour needed to noon Tuesday 12-08, week resets 12-11 21:00 EST" | the week's use at 23:46Z 12-05 and the rate needed | FAC-295: "the provider's `rate_limit_event` in the newest session log" | H15:15 |
| N22 | "a median 7.2 h" | wait for seldon's one lane | FAC-296 | H15:15 |
| N23 | "from 13:15 to about 16:00 EST and seven finished tasks" | how long factory's main was red after SEL-146 and what it blocked | FAC-300, FAC-303 | H15:15 |
| N24 | "seven times"; "fourteen hours" | times the week's usage was reported "not checked"; hours waited for seldon's queue to reach the dirty-tree cause | no script stated (FAC-295 and FAC-294 are the diagnoses) | H15:329 |
| N25 | "five times high (1.2M against 244K)" | the coordinator's hand estimates of task spend against actuals | "take the figure registration prints" | H15:329 |

Not in the 25, also in the handoffs: "the day's limit of 40 check-ins was reached at 15:33 EST and nine changes wait"
(H15:325); "seldon's code still stops at 1.2 times" (H15:15); "F-061's 5 per cent" merge-blocked share (H13:410);
"a yardstick of 10 to 14 changes a day", reported and then withdrawn as his illustration (H14:613); FAC-172 "merged
at 07:00Z" and the stall "began at 07:03Z" (H12:275).

### 4b. The RESULTs' own figures behind N21 to N23 (not from the handoffs)

- "29 per cent used" at 16:35 EST 12-05 (21:35Z), "19.6 hours into a week that began 12-04 21:00 EST and ends 12-11 21:00 EST. That is 1.48 per cent an hour"; needs "1.05 per cent an hour for 67.4 hours"; "The bank counted 26,429,392 tokens: factory 17.5M, critical-thinking-ai 3.4M, squiddy 2.9M, seldon 2.7M"; at 14:30 EST "25 per cent and 1.08 per cent an hour needed". Named source: `scripts/bank_statement.py --allowance`; `docs/evidence/fac295/cause.md`. source: R295:3-10; R295:52-61
- At 13:33 EST 12-05 (18:33:39Z): "`seven_day` utilization 0.23"; "1.39 per cent an hour"; "needs 1.09 per cent an hour". source: A295:14-15
- "135 readings from the provider sat in 71 session logs"; "the bottom of a 172 KB page"; second share "117 of 117 events, against 0 of 1,178". source: R295:16-18; R295:36
- "factory filed 74 filings into seldon in eight days against 44 closed of everyone's, the open count went from 13 to 36"; "Of the 36 open, 21 are named only by one unlaunched task (SEL-152) and 9 by nothing. 10 of 34 full gates did not pass"; lane "busy 21.1 to 22.5 hours of every 24"; "a closed filing took a median 31.6 h"; "waiting is about four fifths of the time from filing to merge". Named source: `docs/evidence/fac296/seldon_flow_measure.py`, `task_trace.py`, `seldon_flow_numbers.md`. source: R296:3-5; R296:32-37; R296:62-67
- Dirty tree: "staged for 16 minutes 45 seconds"; "Eight tasks were refused over two passes, about 11 minutes"; "None of the 28 earlier instances of the class share this cause"; "four times in six weeks in three repositories"; lock hold "0.62 to 0.86 s at 27 MB under a load of 26"; two commits timed "at 2.79 s and 1.46 s"; filing lock held "about 68 s"; first session "328,994 tokens ... against an estimate of 400k". Named source: `docs/evidence/fac294/` scripts. source: R294:20-23; R294:49; R294:76-77; R294:89; R294:130; R294:206
- FAC-294's gate log: "5 failed, 2476 passed in 988 s"; FAC-295: "the full gate ran 2,481 tests and one file failed". source: A296red:8; R295:143-144

---

## 5. Fixes the handoffs say landed in the window, and what each was measured to change

| task | what it fixes, plain words | landed when | measured effect stated | source |
|---|---|---|---|---|
| FAC-163 | the factory finds its own waiting work (an age watch in the tick) | closed completed in FCT-12's window | before: "1,412 silent hours in 14 days, 921 ended by a person or thread". After: none stated as a number; "it filed DIAG-001, DIAG-002 and DIAG-003 by itself, and DIAG-001 launched at 11:42Z". The recount (FAC-173) was withdrawn, to be filed again on or after 2026-12-16 | H12:15; H12:67; H12:275; H12:277 |
| FAC-172 | the age watch reads each dispatcher's last pass record for idle slots | "merged at 07:00Z" 2026-12-02 (02:00 EST) | "did not raise the 4.6-hour stall that began at 07:03Z: find out why before trusting it" | H12:275 |
| FAC-166 | a fix of a review finding starts no new REVIEW; only blocker, major or test-shown findings become work | closed completed in FCT-12's window | before: "29.5M tokens in four days". After: none stated ("watch that no REVIEW is filed on fix-only code, in hazbrief first") | H12:15; H12:72; H12:275 |
| SEL-093 | measured write sets (seldon) | "SEL-093 merged", inside FCT-12's window | none stated; "factory still declares shared record files in nearly every task and exclusive tasks still hold the queue" | H12:15; H12:275 |
| SEL-090 | lands SEL-076's work | inside FCT-12's window | "after 26 hours" | H12:15 |
| SQ-167 (and SQ-166) | squiddy's kit pass pins seldon at a clone | "SQ-166 and SQ-167 merged", inside FCT-12's window | none stated; REVIEW-006-F1 and F2 were merge-blocked again afterwards | H12:15; H12:275 |
| SEL-114 | pinned releases: a process no longer imports seldon from the checkout seldon merges into | "merged and promoted its first release", overnight 12-02 to 12-03 | before: "21 changed results since 11-27". After: none stated; H13:410 lists what would show it did not hold. Later: FAC-296's addendum says factory "imports seldon as an editable install", and H15 says "The mechanism behind the red main is not removed: factory imports seldon live from seldon's main" | H13:15; H13:410; A296red:8; H15:327 |
| FAC-200 | templates and filing sessions stop marking tasks exclusive; Touches names a task's own files | "FAC-200 merged", overnight 12-02 to 12-03 | before: "122.7 task-hours of waiting in 24 hours". After: "factory launched two tasks side by side at 11:38Z" | H13:15; H13:150 |
| SQ-177 (and SQ-172R) | squiddy's `record-pass` no longer writes a ledger line as a check after the session ends | "SQ-177 merged, SQ-172's work landed by SQ-172R", overnight 12-02 to 12-03 | before: "three merge blocks". After: none stated | H13:15 |
| FAC-185, FAC-189 | the age watch finds a queue whose build work has not moved, and a date-gated premise reaches a check-in at first sight | both closed completed in FCT-13's window | none stated; "diagnosed (DIAG-004) before its fix was built" | H13:15; H13:73; H13:96 |
| AR-004 | ai-readiness-kg's main is green again | ran before 10:30Z 2026-12-03 | "ai-readiness-kg's main is green"; "the daily suite lifted the stop at 10:30Z" | H13:15; H13:418; OPC-ark:1 |
| FAC-198 | a step that needs a quiet primary is run by code in a drained window | closed completed in FCT-13's window | ran seldon's event-store cut-over at 2026-12-03T04:53:41Z "without him" | H13:131; OPC-seldon:1 |
| FAC-195 | a failure's class is recognised when its fix is filed | closed completed in FCT-13's window | none stated (its count: "39 of 43") | H13:15; H13:119 |
| SEL-130 (and addendum) | the prior-art gate is narrowed to where a note is written; the look runs by code at every filing | inside FCT-14's window | before: "one retroactive rule held four squiddy tasks for 28 hours". After: none stated | H14:15 |
| FAC-219 | the factory's components get a first baseline, FB-1 | closed completed in FCT-14's window | none stated | H14:15; H14:47 |
| FAC-259 | a shelved state for finished products | closed completed in FCT-14's window | none measured; the item projects "Shelving drops the flowsheet from 7 faulted blocks to 5" if he says so | H14:15; H14:210; OP-shelve:4 |
| FAC-260 | browser fetching and drafting are never put to him | closed completed in FCT-14's window | none stated | H14:15; H14:216 |
| SEL-149 | a filing whose commit did not happen leaves no registered uncommitted file | "finished at 15:21 EST on 12-05 and its release has been installed since 15:30 EST" | "a filing now waits up to 30 s for a held index"; "Both filings waited on nothing and committed at once, through the new code"; not checked: "a live filing meeting a held index since the fix went in" | R294:13-15; R294:25-28; R294:165; H15:15 |
| FAC-300 | factory's Parts-gate test no longer passes the parameter SEL-146 removed | closed completed in FCT-15's window; minute not stated | main green again; red "from 13:15 to about 16:00 EST"; "It does not remove the mechanism" | H15:15; H15:141; A296red:10 |
| FAC-303 | the tasks refused behind SEL-146's red are redriven | closed completed in FCT-15's window; redrive at 20:26Z | blocked tasks "merged by 22:05Z"; the redrives launched fresh sessions instead of landing kept branches | H15:143; R296:23; R294:148-153 |
| FAC-304 | factory runs one build task at a time, on his word | closed completed in FCT-15's window | none stated | H15:15; H15:152 |
| FAC-280 | the spend ceiling is recorded as a measurement and not a stop | closed completed in FCT-15's window | none; "seldon's code still stops at 1.2 times until seldon answers" | H15:15; H15:81 |
| FAC-276 | a raised episode carries the readings his calls show and his nearest past cases | closed completed in FCT-15's window | FAC-296: "the readings arrived at 16.87 h, so FAC-276 changes what is carried and not when" | H15:48; R296:52-53 |
| SEL-146 | (a seldon merge, not a fix of a stop) removed the `registration` parameter | "at about 18:15Z" 12-05 | turned factory's main red; "5 failed, 2476 passed in 988 s" | A296red:7-8; H15:15 |
| FAC-294, FAC-295, FAC-296 | the three read-only diagnoses | all three closed completed in FCT-15's window | findings as in S24, S37, S31 to S34; they filed FAC-298, FAC-301, FAC-302, FAC-305, FAC-307, FAC-308, none landed as of H15 | H15:146; H15:151; H15:156; H15:304-314 |

Title only, closed in the window, with no effect stated: FAC-178, FAC-179 (H13:48-49); FAC-183, FAC-184 (H13:41;
H13:44); FAC-188 (H13:84); FAC-201, FAC-202 (H13:166; H13:174); FAC-207, FAC-209, FAC-210R (H14:58; H14:71; H14:73);
FAC-213 to FAC-218 (H14:32-45); FAC-220, whose effect is visible in the generated list as the check-in title changing
from "the coordinator's check-in found N change(s) that need judgment" to "check-in on N change(s), handled by the
factory, nothing asked of you" from OODA-230 on (H14:46; H14:53); FAC-264 (H15:26); FAC-277 (H15:45); FAC-279
(H15:73), whose test is the one SEL-146 turned red (A296red:8).

---

## 6. What is left, per the newest handoff (FCT-15)

Open tasks as listed (H15:302-314):

- `000205ed` [proposed] Filing from seldon: the event store leaves every repository's working tree, by one cut-over per repository after SEL-096. source: H15:302
- `43fd9c4a` [proposed] Filing from seldon: the tick's bank write was read by a dispatcher pass before its commit, and ten tasks were refused... source: H15:303
- FAC-298 [proposed]: the tick keeps what seldon warned when a filing's own commit did not happen (R294 says it "should be superseded"). source: H15:304; R294:60-66
- OODA-324 [accepted]: check-in on 3 change(s). source: H15:305
- OODA-325 [blocked]: a killed run's settled calls reach the cost ledger; merge-blocked `lane_wrote_outside`. source: H15:306; H15:325
- FAC-306 [proposed]: the extract driver settles a killed kit's spend through the kit's own settle. source: H15:307
- FAC-307 [in_progress]: OODA-306 is superseded by FAC-282; OODA-324 and OODA-325 are each ended. source: H15:308
- FAC-308 [proposed]: a change whose check-in ended without judging it is offered to the next check-in. source: H15:309
- FAC-297 [proposed]: the Library's MCP server. source: H15:310
- FAC-299 [proposed]: the Library's runtime directory is the only one. source: H15:311
- FAC-301 [proposed]: the week's use is one small file the pages' job writes every build. source: H15:312
- FAC-302 [proposed]: the bank holds what he says about the week. source: H15:313
- FAC-305 [proposed]: the bank's reader keeps what the provider's event says. source: H15:314

"STATE AT 19:15 EST, RE-READ BEFORE TRUSTING" (H15:325):

- factory's order after FAC-307: FAC-298, FAC-301, FAC-302 and FAC-305, FAC-297, FAC-299, FAC-306, FAC-308.
- "the day's limit of 40 check-ins was reached at 15:33 EST and nine changes wait for 19:00 EST."
- critical-thinking-ai: one lane; three pilot drafts in `docs/drafts/pilot/`; CTAI-083 running.
- seldon: "SEL-145 was refused at 17:28 EST and SEL-147 is running"; read SEL-145's refusal and SEL-147's gate first.
- "squiddy: not read all day beyond its queue."

"OWED AND NOT DONE" (H15:327):

1. Fetching: "nothing was fetched".
2. "The renames outside factory (squiddy's `library` graph, `central_library`, wintermute's `library/`, seldon's library arm) are proposals filed to owners."
3. "Workers are still frozen; the condition is met on its face; lifting it is his."
4. "The mechanism behind the red main is not removed: factory imports seldon live from seldon's main."
5. "Three ordering edges FCT-15 put in seldon ahead of SEL-145, 147 and 148 for SEL-149 are spent; remove them if they still show."
6. "The three pilot drafts' repetition and the invented first-person paragraph are not filed."

From the One line (H15:15): "nothing outside factory is renamed yet"; "seldon's code still stops at 1.2 times until
seldon answers".

Also left open in the three RESULTs (not in H15's lists):

- seldon SEL-153 (the dispatcher's record commits wait for a held index): "filed, not launched". source: R294:15-17
- The kept branch `worktree-quirky-waddling-meadow` still holds FAC-294's first-session commits. source: R294:157-160
- FAC-307's wrong `lands` edge "was not undone". source: R296:88-90
- Recommended, not filed: the age watch's point to look for a red re-gate (16.81 h); a stop that leaves named repositories running or holds build tasks and not check-ins. source: R296:76; R296:81
- Seldon filings named as already filed and open: `3d50239c`, `ccb65b31`, `d5747148`, `b274a116`, `4da8d355`. source: R296:75-80
- Not checked by FAC-296: SEL-147's gate; "Why four filings older than 83 h stay open after the tasks naming them completed"; seldon's ordering rule in code. source: R296:39-44
- Seen and not filed by FAC-295: the page's table by purpose shows manage 0 while the grants count 4,497,844 tokens of check-ins as manage. source: R295:155-157
- From H14 and not repeated in H15: the graceful stop at the weekly limit ("it is a seldon change and he has not said go"); the arnold item ("his and unanswered"); DN-020 "committed as a draft with no prior-art verdict". source: H14:609

---

## 7. Anti-patterns named in the files

Numbered anti-patterns (the page is `scripts/anti_patterns.yaml`, per R294:137):

- **AP-12**, "a cause found, written down and never owned": hazbrief-mcp commit `eb7a9983` of 2026-10-24 "named a registration commit lost to a race with the dispatcher's record commit; it was fixed by hand and filed nowhere, and the same collision refused eight factory tasks on 2026-12-04". source: R294:134-136
- **AP-19**: "the anti-patterns page records DIAG-013's count on AP-19: eight landing sessions, one completion and three d..." (title only, FAC-273); "AP-19 records the count that named a cl..." (title only, FAC-275). No dates given. source: H14:285; H15:34
- **AP-20**: "FAC-194's finding is added as AP-20" (file name only). source: H13:241
- Title only, no number given: "a fix that undid a safeguard it did not model" (FAC-230's cause; FAC-231, FAC-232); "a stop that reaches processes it did not start" (FAC-253). source: H14:84-86; H14:171

Named in prose, with the dated instances the files give:

- **Fixing before the cause is known / a patch where a diagnosis was owed.** His words 2026-12-02 08:32 EST (13:32Z): "Do not just patch something without ever doing the analysis." Instances: FCT-13 "Filed a patch for the age watch from where the symptom showed; he asked whether it was a kludge and it was"; "the failure is at the class (seldon's event store, 16 fixes in 11 weeks before the class was named)"; the 4.6-hour stall of 12-02 is given as the case done in the right order. source: H13:15; H13:406; H13:420
- **A cleared block is not a diagnosed one.** Instance: the dirty tree of 2026-12-04 23:07 to 23:24 EST, cleared by hand by thread FCT-14 and "reported ... fixed with the cause unread". R294 condition 8: "The refusal was read as a wait, and a hand ending it as an answer." source: H14:15; H14:613; R294:78-79; R294:102
- **A filing is a report nobody owns.** Instance: FCT-13 "Wrote a filing to seldon for a diagnosed fault and waited". Related counts: H12:277 three filings "with no answering task"; H13:414 four causes "Each is a filing with no answering task"; R296:35-36 "Of the 36 open, 21 are named only by one unlaunched task (SEL-152) and 9 by nothing". source: H13:420; H12:277; H13:414; R296:35-36
- **Reporting from a status word instead of the record.** Instances: 12-01/12-02 FAC-158 reported free to launch from "ready"; ""ready" in the task list and "refused: []" both hid every stall this thread found"; 12-02/12-03 two squiddy replays reported landed from "completed" when "both RESULTs opened HALTED"; FCT-14 "Reported counts and states it had not re-read as if current" and "Argued against the erratum mechanism (SEL-123) after it had already been built, from state three hours old". source: H12:273; H12:279; H13:420; H14:613
- **A missing number reported as a status.** Instance: FCT-15, "not checked" seven times over fourteen hours on 12-05; R295 traces the set-up to FCT-14's item 8, "say what was not checked", which "FCT-15 did, seven times". source: H15:329; R295:20-22; R295:92-93
- **A thread promises work it cannot wake itself to do.** Instances: FCT-12 (the 07:00 report, "the thread's timer had ended and nothing read the pass log overnight"); FCT-14 ("Said it would keep fetching through the day and did nothing"); FCT-15 ("A thread acts only when woken"). source: H12:279; H14:613; H15:329
- **Opening with a folder request / telling him a shell or folder is missing.** "the complaint he has repeated in every thread"; instance FCT-12. source: H12:273; H12:279
- **Asking him what a standing rule answers.** Instance: FCT-14 "Asked him whether to use the browser and whether drafting could start"; his words 2026-12-04 06:48 EST (11:48Z): "I think the term human in the loop just means speed bump or blocker". source: H14:605; H14:613
- **A refusal or hard threshold as the control.** His words 2026-12-02 08:53 EST (13:53Z): "there shouldn't be any refusal ... I don't want to create a bunch of brittle processes"; 2026-12-04 23:31 EST (04:31Z 12-05): "I don't want to create these hard thresholds that become theater and stupid refusals". Instances: FCT-13 "Proposed a refusal as the control for fixes without analysis; he ruled refusals out"; FCT-14 "one retroactive rule held four squiddy tasks for 28 hours". source: H13:406; H13:420; H14:15; H14:605
- **A control that checks a stand-in for the state it was built to keep.** Three cases of 2026-12-03: the prior-art gate (109.4 task-hours, 8 tasks), the return (88.5, 7 tasks), the completion guard (13.3, 5 tasks). source: OP-sfv:4; OP-sfv:15-23
- **Repeat blocks / "repeat customers".** His words 2026-12-02 22:13 EST (03:13Z 12-03): "I don't like repeat customers and I don't like repeat blocks". Instances named in H13: seldon imported from the checkout it merges into ("21 changed results since 11-27"); templates marking tasks exclusive; squiddy's `record-pass` ("three merge blocks"). source: H13:15; H13:406
- **"Doing donuts in the parking lot or playing Plinko"; "still breaking shit, trying to move too fast".** His words 2026-12-03 06:41 EST (11:41Z). source: H13:406
- **"Fueling a dumpster fire".** His words 2026-12-05 15:20 EST as corrected 15:22 (20:20Z). source: H15:323
- **"Vibe coded hell scape".** His words 2026-12-05 13:44 EST (18:44Z), on the unread usage. source: A295:7
- **A review's fixes reviewed again at full weight (the review loop).** "the review chain was measured as a loop in every repository (29.5M tokens in four days)"; instance: hazbrief's REVIEW session "filed two fix tasks an hour later". source: H12:15; H12:279
- **Filing more than the queue or the plan can take.** Instances: FCT-12 "Filed five factory tasks in a day, two off the critical path ... into a queue that runs one at a time"; FCT-14 "Filed three tasks on one plan item and had two refused"; his words 2026-12-01 20:52 EST (01:52Z 12-02): "not create new work unless that new work is necessary". source: H12:271; H12:279; H14:613
- **Ordering edges used to push work forward.** Instances: FCT-13 "nine times"; FCT-15 one edge that "delayed one task and moved none", and three more "spent"; FAC-296's unintended `lands` edge on 12-05. source: H13:420; H15:327; H15:329; R296:83-92
- **A producer's merge reaches a consumer untested.** "a producer's merge changes a consumer's runtime with no test of the consumer run first, and the consumer's main goes red for every task until someone notices". Instances: SEL-146 on 2026-12-05 at about 18:15Z; "seven red gates" (R296 condition 6); "21 changed results since 11-27" (H13). source: A296red:10; R296:79; H13:15
- **A red merge gate retried without being classed.** Listed as a cause with no task (DIAG-001, DIAG-005); a seldon filing of that name dated 2026-12-02 is listed in R296; instances of redrive without diagnosis: squiddy REVIEW-006-F1/F2 (12-01/12-02), CTAI-067 ("not by a redrive"). source: H13:412; H13:414; H12:275; R296:102
- **A redrive that launches a fresh session instead of landing the kept branch.** Filed in seldon 2026-12-04; instances 2026-12-05 20:26Z to 20:51Z (FAC-294, FAC-295, and "five other tasks the same way"). source: R294:148-156; R295:146-148
- **Superseding the original before the replay's work is on main.** Instance: FCT-13, squiddy's two blocked originals. source: H13:15; H13:420
- **Waiting on another queue while lanes are idle.** Instance: FCT-15, fourteen hours on 12-05 for seldon's queue to reach the dirty-tree cause; his words 13:25 EST (18:25Z): "Why are you not firing up fable tasks on these issues to find root cause?" source: H15:323; H15:329
- **Treating his illustrations, jokes or suppositions as settled.** Instances: FCT-12 ""personality" as writing style"; FCT-14 "a yardstick of 10 to 14 changes a day when he was illustrating"; FCT-15 "Relayed the name Biblioteca to him as settled; it was his joke"; his words 2026-12-05 07:30 EST (12:30Z): nothing he says is a "ruling". source: H12:279; H14:613; H15:323; H15:329
- **Hand estimates instead of the printed figure.** Instance: FCT-15, "five times high (1.2M against 244K)". source: H15:329
- **Two tasks under one number.** "Two factory tasks carry the number 168 and two the number 170 (one of each was filed by code with a lower-case name)". The generated lists also show two FAC-180 (H12:103; H12:105) and two FAC-249 (H14:155; H14:157). source: H12:277
- **A record that held the pieces, unjoined.** "seldon's own docstring names the staged state as one that must not be left; a hazbrief commit of 2026-10-24 says "registration's own commit lost a ref race"; and FAC-29's RESULT says the tick's filings can never leave the tree dirty". source: R294:104-106

---

## Places where the files give two values for one thing (as written, not resolved)

- Tasks blocked behind SEL-146's red: "seven finished tasks" (H15:15); "five finished tasks" at 15:00 EST (A296red:9); "The five ... (and FAC-295) ... There was a seventh, OODA-324" (R296:23-24).
- CTAI-078's redrive: "at 18:32Z" (R296:18); "at about 18:35Z" (A296ctai:7).
- Changes waiting at the 12-05 day limit: "2 change(s)" at 20:33:19Z (OP-limit05:19); "Nine changes wait" (R296:30; H15:325).
- Rate needed to noon Tuesday: 1.09 at 13:33 EST (A295:15); 1.08 at 14:30 EST (R295:9); 1.05 at 16:35 EST (R295:5); 1.04 at 18:46 EST (H15:15). Per cent used at those times: 23, 25, 29, 32.
- Earlier instances of the dirty-tree class: "The task file says 29 earlier instances ... it has 30 now, and 28 are earlier" (R294:127-128).
- The dirty tree's date: "2026-12-04" and "2026-12-05" are "the same episode: 23:07 to 23:24 EST on the 4th is 04:07 to 04:24 UTC on the 5th" (R294:125-126).
- "fourteen hours" is used for two different things: the usage reported "not checked" (R295:16; FAC-295's title) and the wait for seldon's queue to reach the dirty-tree cause (H15:329).
- Check-in day limit on 12-05: "15:33 EST" (H15:325) and "20:33Z" (R296:29) and "2026-12-05T20:33:19Z" (OP-limit05:19) agree.
- SEL-146's merge: "about 18:15Z" (A296red:7) and red "from 13:15 ... EST" (H15:15) agree.
