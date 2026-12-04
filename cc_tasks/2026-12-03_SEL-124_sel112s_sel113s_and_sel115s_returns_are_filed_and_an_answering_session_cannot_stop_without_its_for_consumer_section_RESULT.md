# RESULT: SEL-124, the returns of SEL-112, SEL-113, SEL-115 and SEL-116 are filed, and an answering session cannot stop without its For <consumer> section

**Task:** SEL-124 (`9a2eb0c8`). **Branch:** `worktree-abstract-stargazing-beaver`, based on main at `9556d5ee`.
**Commits:** `f77df245` (Part A, the four sections), `6bfb656d` (Part B), and this RESULT.
**Addenda:** ADDENDUM 01 (SEL-116's return is landed in Part A with the other three). Done: SEL-116 got its
section and its return, and its completion was attempted, the same as the other three.

Recall used: seldon:2026-12-03_SEL-117_sel106s_result_gets_its_for_factory_section_its_return_is_filed_and_sel106_is_completed

- SEL-117's RESULT changed the approach. It showed that `seldon cc complete` on a task blocked
  `return_unfiled (merged)` is refused by R41 (`blocked_ungated`), not by a missing section on main. So I expected
  that refusal, recorded it and stopped there, without `--ungated` and without running a gate on main. Its
  `**Title:**` plus `**Nothing to build:**` form, with each header's value on one line, is the form used here.
- The other hits (the RESULTs of SEL-112, SEL-113, SEL-115 and SEL-106, AD-036-R16, SEL-052, and squiddy SQ-180) are
  the material the task names. I read them as inputs, and they did not change the approach.

Spend: 207,651 tokens at the Part B boundary (`seldon dispatch part-complete --part B`, wall 3,548 s), against the 0.8M estimate. It was 128,956 at Part A (wall 230 s).

## Part A: four sections, four returns, four refused completions

1. **Read.** I read in full:
   - SEL-117's task file and RESULT;
   - `seldon/core/returns.py`: `consumer_section`, `HEADER_NOTHING`, `write_return` and `_complete_at_filing`;
   - the task files, addenda and RESULTs of SEL-112, SEL-113, SEL-115 and SEL-116;
   - the four factory filings they answer: `dd54e2e6`, `a16f4a24`, `0ce7f383` and `56b7439a`.

   One check made before writing: `seldon release status` showed `current` at main's newest package commit
   (`b7526adf`). Its tree holds:
   - `branch_kept` in `dispatch_worktree.py`;
   - `parallel_held_to_one` in `qc.py`;
   - `network_refusal` in `controls.py`;
   - `ceiling_absent` in `stations.py`.

   So all four changes already run in factory's dispatcher through the release its console script repins to. Factory
   needs no repin step. `factory/.claude/worktrees/` holds 3 trees, down from FAC-122R's 20.
2. **The sections.** A `## For factory` section was appended to each RESULT. No other line was changed: the diff in
   `f77df245` is 106 added lines and 0 removed. `consumer_section(text, {"factory"})` parsed all four:

   | RESULT | headers | form |
   |---|---|---|
   | SEL-112 | Title, Spend, Parts | steps |
   | SEL-113 | Title, Nothing to build | nothing to build |
   | SEL-115 | Title, Spend, Parts | steps |
   | SEL-116 | Title, Nothing to build | nothing to build |

   Why each form:
   - **SEL-112: steps.** Step 0 checks that the rule is in the current release. Then factory:
     1. re-runs `scripts/disk_where.py` beside FAC-122R's table;
     2. names why each remaining tree stays;
     3. counts the `worktree_removed` events with `branch_kept: true`;
     4. removes nothing by hand.

     The SEL-114 repin named in SEL-112's Follow-ups is answered in the section's text: factory runs `current`, so it
     has no repin step.
   - **SEL-113: nothing to build.** Factory's own record `factory:F-061` counts. A record that does not count now
     holds the pass to one lane and no longer refuses it.
   - **SEL-115: steps.** The tool gate now refuses WebFetch, WebSearch and MCP calls that a session's Network header
     does not admit. So factory:
     1. reads its open task files for network needs that their headers do not admit;
     2. corrects those headers by addenda, and files any need no header can name as a seldon finding;
     3. points FAC-139's guards tally at the three new event types.
   - **SEL-116: nothing to build.** The fix is in seldon's ceiling. The section says that FAC-139's tally can now
     read `ceiling_absent`.
3. **The returns**, run from this worktree with `python -m dotenv -f .env run -- python -m seldon cc return <task file>`,
   in task-number order. Each exited 0. The lines that matter, verbatim; decision bindings and recall are omitted:

   ```
   Registered: FAC-241 read sel 112 s answer to filing dd54e2e6 a finished task s worktree is
   filings_close_at_merge: filing(s) dd54e2e6 stay open until task d0cedd1b merges; its work is not on main yet (SEL-111, AD-036-R17 as amended)
   return filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-241_read_sel_112_s_answer_to_filing_dd54e2e6_a_finished_task_s_worktree_is.md (task 625d5b1e)

   Registered: FAC-242 read sel 113 s answer to filing a16f4a24 a pass whose parallel opt in
   return 75d4ffdc completed at filing: nothing to build (the change is in seldon's dispatcher, which factory runs through seldon's current release; factory's own opt-in record factory:F-061 counts, so no factory file or setting changes.); its lines recorded
   filings_close_at_merge: filing(s) a16f4a24 stay open until task a0f91444 merges; its work is not on main yet (SEL-111, AD-036-R17 as amended)
   return filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-242_read_sel_113_s_answer_to_filing_a16f4a24_a_pass_whose_parallel_opt_in.md (task 75d4ffdc)

   Registered: FAC-243 read sel 115 s answer to filing 0ce7f383 the network header is held at
   filings_close_at_merge: filing(s) 0ce7f383 stay open until task c22be401 merges; its work is not on main yet (SEL-111, AD-036-R17 as amended)
   return filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-243_read_sel_115_s_answer_to_filing_0ce7f383_the_network_header_is_held_at.md (task d5b9fd9e)

   Registered: FAC-244 read sel 116 s answer to filing 56b7439a a spend that reads as zero ge
   return a68175a7 completed at filing: nothing to build (the change is in seldon's dispatcher, which factory runs through seldon's current release; no factory file, setting or task header changes.); its lines recorded
   filings_close_at_merge: filing(s) 56b7439a stay open until task 6852ac41 merges; its work is not on main yet (SEL-111, AD-036-R17 as amended)
   return filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-04_FAC-244_read_sel_116_s_answer_to_filing_56b7439a_a_spend_that_reads_as_zero_ge.md (task a68175a7)
   ```

   - FAC-242 and FAC-244 were walked to `completed` when they were filed.
   - FAC-241 is `**After:** ..., seldon:d0cedd1b`, and FAC-243 is `**After:** ..., seldon:c22be401` (AD-036-R35).
     Neither launches in factory until SEL-112 and SEL-115 are completed in seldon.
   - The four filings stay open. The reason is the one SEL-117 recorded: the producing tasks are `blocked`, and this
     checkout is not on `main`.
   - This worktree's tree stayed clean after each run. The store is not in the tree (AD-040).
4. **The completions were refused.** `seldon cc complete <task file>` exited 1 for each of SEL-112, SEL-113, SEL-115
   and SEL-116. The refusal was the same verbatim each time:

   ```
   ERROR: blocked_ungated: this task is blocked, so the dispatcher did not merge it, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). Run `seldon gate main` (or `seldon gate run --full` on main) and complete it once that passes, or complete it with `seldon cc complete <file> --ungated "<reason>"`, which records the override on the task.
   ```

   This is R41, the refusal SEL-117 met. It is not the "main's RESULT lacks the section" refusal the task
   anticipated. I went on as the task says. I did not use `--ungated`, the operator's override. I did not run a full
   gate on main, which is the dispatcher's scheduled gate (AD-034-R38). I redrove nothing.

Part A's acceptance, on this branch: `grep -q "^## For factory"` passes on all four RESULTs.

## Part B: an answering session cannot stop without its consumer section

**Test first.** `tests/test_sel124_answering_session_stops_with_its_consumer_section.py` has 9 tests. They drive the
Stop hook as `test_sel052_stop_gate_dirt.py` does: the command line from the launch settings and a session worktree
in a temporary git repository. The Answers ref resolves in the test graph, because the hook is given its credentials.

The cases:
- No section, or a section with a title and no body: the gate blocks. The reason names `## For consumer`, the
  consumer, `docs/conventions/dispatched_session_protocol.md` and "The RESULT's section".
- A section with steps, or a `**Nothing to build:**` section with its reason: the gate passes this check.
- A `**Nothing to build:**` header with no reason: the gate blocks, as `write_return` refuses it.
- No `**Answers:**` header: the check does not apply, and no `answers_section` is recorded.
- No RESULT yet, with Part A declared: the Part's `test -f ..._RESULT.md` check is the only failure.
- An Answers ref that does not resolve: the check is `unrunnable` (`answers_unresolved`), and the session is not
  held.
- The gate and `write_return` judge with one function (`section_refusal`).

On main's code 7 failed and 2 passed (`docs/evidence/sel124/red_on_main.txt`). The two that passed are the
no-Answers case and the no-RESULT case, which must pass before and after. With the change, all 9 pass.

**The code.**
- `seldon/core/returns.py`:
  - `section_refusal(section, consumer)` holds the judgment `write_return` applied inline. A section is refused when
    it is missing or has no body, when it sets a header the writer owns, or when its `**Nothing to build:**` header
    has no reason. `write_return` now raises through it with the same causes.
  - `answering_section(project_dir, config, task_text, result_path)` returns None when there is no Answers header or
    no RESULT. Otherwise it resolves with `resolve_all` and `consumer_names`, reads with `consumer_section`, and
    returns `{consumer, refusal}`.
  - `PROTOCOL_LINE` names the protocol line the message cites.
- `seldon/core/stations.py`:
  - `answers_section_reading` reads the RESULT in the session's tree (`cwd`) through `answering_section`. It returns
    `skip`, `pass`, `fail` (with a message) or `unrunnable` (with the error).
  - `stop_gate` adds the reading as a check row (`part: answers`). A `fail` is a failure under the same ceiling and
    `no_progress` rules as a failing check. An `unrunnable` reading never blocks. The record carries
    `answers_section`. The block reason adds "or its RESULT lacks the section its return is written from".
- No copy of the parser. The merged finish's block is unchanged. One ordering moved: `write_return` now refuses a
  `**Nothing to build:**` header with no reason before it allocates a number, not after.

**Files outside the declared Touches.** `seldon/core/returns.py` holds the shared judgment. The task's "read the
section with `returns.consumer_section` ... Do not copy the parser" is met by moving the inline refusals into one
function both callers use. `docs/decisions/register/pending/` holds the amend record.

**The decision.** `docs/design/AD-036_ADDENDUM_25_an_answering_session_stops_only_with_its_consumer_section.md`
names the five instances and SEL-116, and gives the prior art:
- source inspection and poka-yoke (Shingo 1986);
- the Stop hook as a completion gate (FRICTION-002 Part C);
- one reader for one judgment.

The amend record is `docs/decisions/register/pending/00001_78509d8e3e803255_seldon-ad-036-r16_amend.yaml`
(`seldon:AD-036-R16`, amendment 25.1, decided by `cc:9a2eb0c8`), and `seldon decision check` reports
`register: clean`. The protocol's "The RESULT's section" bullet gains one sentence: the Stop gate refuses a session's
end while its RESULT exists without the section, or with one the return could not be written from.

**Checks.**
- `check: python -m pytest tests/test_sel124_answering_session_stops_with_its_consumer_section.py -q`: 9 passed.
- Related subsets (`-k "returns or sel013r or stop_gate or stop_hook or sel052 or sel116 or sel111 or sel074 or
  sel082 or loop001"`, `-n 6`): 194 passed.
- `pyflakes` is clean on the three changed Python files.
- Full suite: `python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6 -p no:cacheprovider` with the worktree on `PYTHONPATH`, on `6bfb656d`: **5,099 passed, 8 skipped in 2,426 s, EXIT=0**.

## Limits and observations

- **The check needs the graph in the Stop hook.** It resolves the consumer the way the finish does, which reads
  Neo4j. The hook loads the primary checkout's `.env` through `load_project_config`. Where the graph cannot be read,
  the check is `unrunnable` and does not hold the session. That case falls back to today's behaviour: the finish
  blocks `return_unfiled (merged)`.
- **The four answered tasks still need completing**, and their filings still need closing. That is the next
  check-in's work, below. SEL-117 recorded the same R41 observation: `held_remedy` says "return, then complete" for
  `return_unfiled`, and R41 refuses the completion until a full gate of main is on record.

## For the next check-in (SEL-112, SEL-113, SEL-115 and SEL-116 are not done until these run)

1. After this branch merges, and once a passing scheduled full gate of main is on record (or with the operator's
   `--ungated`), run these in the seldon primary checkout, in this order:
   - `seldon cc complete cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md`
   - `seldon cc complete cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md`
   - `seldon cc complete cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md`
   - `seldon cc complete cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md`
2. Then, also in the seldon primary checkout, run `seldon cc return <task file>` for the same four task files. Each
   finds its existing return (FAC-241 to FAC-244) and writes no second one. On main, with the task `completed`,
   `work_on_main` answers yes, and filings `dd54e2e6`, `a16f4a24`, `0ce7f383` and `56b7439a` close.
