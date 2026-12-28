# RESULT: SEL-362, three counts: tests removed in silence 13, addenda missed 0, runs left behind 5

1. **Tests removed in silence: 13, in 7 of 2,501 merges since 2026-11-01.** None was a check on living code: each was replaced by another test or went with the code it tested. No skip was added in silence to an old test. A small build is filed: **SEL-363** (`644eab25`), not urgent.
2. **Addenda missed or misread: 0.** No open task carries three or more. Nothing is built; the filing is closed with this count.
3. **Sessions that left a run of their own going: 5 of 2,169 since 2026-12-01**, for 29 seconds to 40 minutes. No damage, but two finished test runs went unread and the suite was run again. A build is filed: **SEL-364** (`c0311e38`). Nothing is left on the machine now.

**Task:** `cc_tasks/2026-12-28_SEL-362_filings_c04cc96e_e8cb6fd1_and_793d0976_are_answered_three_counts_from.md` (`e618e7e9`). There were no addenda.
**Branch:** `worktree-fluffy-wobbling-kettle`. No code was changed, no test suite was run, and only processes I started were stopped.
Recall used: seldon:2026-12-18_SEL-264_filing_6dc2072b_is_answered_a_branch_that_deletes_a_test_file_runs_its_readers_and_importers_RESULT, seldon:2026-12-25_SEL-302_a_dispatched_session_stops_only_what_it_started_so_one_pkill_no_longer_takes_down_the_machine_RESULT

## For factory

**Nothing to build:** each of your three filings is answered by its count, and the two builds that follow are seldon's own tasks.

| Filing | Answer |
|---|---|
| `c04cc96e`, a deleted or skipped test | Some were silent: 7 merges, 13 tests. SEL-363 builds it. It **names** the test at the finish and does not refuse. Refusing a removal the task file does not name would have held 67 of 72 merges to catch 7 that lost nothing. |
| `e8cb6fd1`, a chain of addenda issued as one text | Closed with the count: 0 missed, 0 open tasks with three or more. `seldon task consolidate` is not built. |
| `793d0976`, one command that stops a session's own run | Found 5 times. SEL-364 builds the command and makes the dispatcher's stop use it. A session that ends by itself has its runs named, not stopped: all five runs were useful. FAC-644 (Archon) had not reported; SEL-364 says to read it first. |

Your FAC-546 reading holds, with one correction: the ai-readiness-kg tasks it lists as never opening an addendum have RESULTs that say it was read or applied.

## What the dispatcher does with a session's runs today

- **The session ends by itself:** nothing. No stop, no list, no record.
- **The dispatcher stops it:** the signal goes to the session's process group. The Claude CLI gives every Bash call a group of its own, and seldon's own start line (`setsid`) does too. On a tree of my own, 2 of 4 children survived the dispatcher's stop, and 4 of 4 survived a normal end.

## Limits

- **Part C is a floor.** A plain test run that writes no event and no squiddy record leaves nothing to compare with the session's end. Three sessions cannot be told (CTAI-134, CTAI-143, SQ-256). SEL-364 adds the missing record.
- **My first scan was weak.** Read alone, the logs gave 1 of the 5. The other four came from two other records: events written after the session's last line, and squiddy's own run records.
- **Part A sees removals and skips only.** A test that stays and checks less is not seen, nor is work that reached main by hand.
- What the Claude CLI does to its own children when it is stopped was not tried. SEL-364 has to find out first.

## Where to look

- `docs/evidence/deleted_tests/README.md`, `docs/evidence/addenda_chains/README.md`, `docs/evidence/owned_stop/README.md`, each with its scripts and outputs beside it.
- Raw session commands are not kept in the repository, and arnold's sentences are left out because that repository is private.

## Outside Touches

The two task files, SEL-363 and SEL-364, were written and registered on main by `seldon cc file`, as this task asks.

**Spend:** about 700k tokens against an estimate of 600k. Reading the session logs by hand for Part C took the most.
