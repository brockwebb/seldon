# RESULT: SEL-298, filing ad943b1d is answered: a session that ends with a RESULT and an unrecorded Part is told once, while it can still record it

**Done: Part A.** A session that ends with a RESULT and a Part it has not recorded is now refused once, with the exact command
for each Part. Its next Stop lets it go. The launch line names the option and the rule.

**An incident I caused needs reading: see "Incident" below.** At 05:12:39 local a mistyped `pkill` of mine ended Neo4j, a running
squiddy session and other processes on this machine. Neo4j is back. Two scheduled jobs did not finish and are listed there.

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-298_filing_ad943b1d_is_answered_a_session_that_ends_with_a_result_and_an_u.md`. No addendum.
**Failure class:** kind:parts_not_in_merge | seen before: 7 (seldon:SEL-169, seldon:SEL-171, seldon:SEL-205, seldon:SEL-233, icsp_notebook:ICSP-013, seldon:SEL-256, squiddy:SQ-257) | cause: `stop_gate` reads only the Parts a session declared complete, so a session that recorded none ends on its first Stop with no check run, and the missing records are first read after the merge (record: squiddy event 7901bae8-17b8-4489-8a4c-62f057d7d118; seldon/core/stations.py `stop_gate`) | change: removes the cause | sfv: T5
**Recall used:** seldon:2026-12-03_SEL-124_sel112s_sel113s_and_sel115s_returns_are_filed_and_an_answering_session_cannot_stop_without_its_for_consumer_section_RESULT, seldon:2026-12-04_SEL-143_filing_a9104ae4_is_answered_a_session_branch_carrying_a_merge_commit_is_refused_at_its_own_finish_RESULT, seldon:2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_filings_at_the_merge_RESULT
**Decision:** AD-037-R38 (`docs/design/AD-037_ADDENDUM_19_a_session_is_told_of_a_part_it_did_not_record.md`), register record pending.

**Written by two launches.** The first did the work and wrote this file, and its merge gate passed (188 tests). Its finish then blocked the
task `database_unavailable`: the dispatcher's log shows a broken connection to Neo4j at 05:53 local. The likely cause is the Neo4j
stop described under "Incident", which broke the connection the dispatcher had opened earlier. The second launch found nothing to rebuild. It read the change, cherry-picked
the first launch's five commits from `worktree-groovy-imagining-sutherland` onto main at `69b6b2c2` without a conflict, and re-ran the six
test files nearest the change: 45 passed. "I" below is the first launch.

## The filing's three questions

1. **Should the Stop gate tell the session?** Yes, once per launch. A session that stops early on purpose says why in its RESULT and
   ends at the next Stop. After an andon nothing is asked.
2. **Should the launch line name the option and the rule?** Yes: "For each Part you finish, run `seldon dispatch part-complete --part
   <name>` from here, also when the task has only one: a task merged with a Part unrecorded is blocked, not completed."
3. **Should it be declined?** No. It is rare, and the change is small.

## What changed

- **Which Parts are missing is the finish's own reading** (`parts_reading`), so the gate asks for what would block and nothing else.
- **It also reads the session's own HEAD.** My first form read main alone. The replay showed that a resumed session carrying an
  earlier launch's commits would have been asked for a Part it does not owe. A test holds that case.
- **The second Stop's verdict is unchanged by the ask.** So is the first's. The ask is recorded as `parts_unrecorded` and is not a
  failure, so it keeps no branch off main and is no round of the no-progress rule. The finish's rule (SEL-111) is untouched.

## What the replay showed

19 of 2,083 sessions since 2026-11-24 would have been asked. Ten had finished the Part, nine had left it unrecorded on purpose, so
the reading was not narrowed. The margin is small. `docs/evidence/unrecorded_parts/replay.md` has the names and what the records
cannot show; `prediction.md` says what would refute the change.

## Tests

- New file: 10 of 13 red before the change (`red.txt`), the carried-branch case red on the first form
  (`red_carried_branch.txt`), all 15 green now. The acceptance command's three files pass, 30 tests, run as three processes (`green.txt`).
- 46 test files that touch the gate or the launch line were run. One test fails and is not this change's:
  `test_every_dispatch_block_in_the_portfolio_is_held_at_one` reads other repositories' `seldon.yaml`; SEL-290 recorded it red on main.
- The serial transcript was edited in that one sentence, not re-recorded, and the code reproduces it byte for byte.

**Files outside Touches:** `tests/test_sel124_answering_session_stops_with_its_consumer_section.py` (its planted sessions had a RESULT and
an unrecorded Part, so three tests now record it) and `docs/conventions/dispatched_session_protocol.md` (one sentence).

## Incident

**What I ran.** To stop my own test run I used `pkill -f "p no:cacheprovider.*" -u "$USER" -n`. On macOS, options after the pattern
are read as more patterns, so it sent SIGTERM to processes with `brock` in their command line, which every path under his home has.

**What it ended.**
- **Neo4j.** It shut down cleanly (log: "Stopped." at 10:13:20Z). It was down until 10:21:44Z, and dispatchers that ran in between
  refused with `database_unavailable`. I started the same instance with its own launcher and Java; every database reads online.
  It now runs outside Neo4j Desktop's control, which may show it oddly until he restarts it there.
- **squiddy's SQ-265 session**, 64 minutes in. squiddy's dispatcher relaunched it at 10:34:37Z. The first session's tree
  `.claude/worktrees/piped-dreaming-map` was kept, with uncommitted files in it.
- **arnold's `governed-catalog` job**, during its projection into Neo4j, and **ai-readiness-kg's `airkg-daily-suite`**. launchd shows both
  ended by signal 15. The arnold job's log stops at 05:12:40; when the other was ended I did not establish. Neither had been
  run again when I looked, and I did not run them.
- **Apps and servers**: Claude Desktop's helpers and MCP servers, a Chrome helper, factory's Hive server and two local dashboards. They
  were running again within a minute. Other processes may have been ended that I could not see.

**For Brock, in a shell, in any order:**

```
launchctl kickstart gui/$(id -u)/com.arnold.governed-catalog
launchctl kickstart gui/$(id -u)/com.brock.airkg-daily-suite
```

Both also run by themselves tomorrow, at 02:00 and 04:30. Until the first has run, arnold's governed graph may be half projected.

## For factory

**Nothing to build:** the change is in seldon's Stop gate and launch line; factory gets it with its next seldon release.

A session that ends with its RESULT written and a Part not recorded is now told so once, with the command to run. If the Part is not
finished, it says why in the RESULT and ends at the next try. The launch line now says to record each Part, by name, even when there is only one.

Factory's own sessions did this most: five of the nineteen found, each recording only its last Part.
