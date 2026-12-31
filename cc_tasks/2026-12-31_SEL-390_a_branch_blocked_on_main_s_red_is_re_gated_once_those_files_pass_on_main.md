# SEL-390: a kept branch blocked on main's red is re-gated once the files main was red on have passed on main, not once the whole suite has

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-31. **Authored by:** factory OODA-681 (the coordinator's check-in; F-044, DN-003), from SEL-374's block and seldon's event store at 2026-12-31T02:07Z.
**Governing:** AD-034-R42 as amended by Amendments 38.1, 40.1 and 63.1 (which reds are re-gated by code, once, and when); AD-034-R26 (nothing merges without a gate that passed on the tip it merges); AD-034-R39 (the closure); factory F-027 item 2 (red twice is a park); the tdd and fixing-a-fault skills.
**Prior art:** internal: ADDENDUM 63 section 2 and ADDENDUM 38 section 2, with the held copies they quote. Memon and others 2017 read a test's move from FAILED to PASSED as its repair, file by file; ADDENDUM 63 follows that for the branch that holds a repair, and this task asks for the same reading for the branches that wait for one. No search beyond the held record was made for this file.
**Failure class:** kind:merge_blocked:regate_red | seen before: 103 (hazbrief-mcp:HB-217, seldon:SEL-041, hazbrief-mcp:HB-221, hazbrief-mcp:HB-223, seldon:SEL-045, seldon:SEL-043, seldon:SEL-051, factory:FAC-73, ...) | cause: `gate_plan.r42_due` waits for a passing full gate on main, and since merge gates are bounded only main's scheduled run gives one, so a branch whose failing file main has already repaired waits while main is red on other files (record: seldon/core/gate_plan.py `r42_due` and `_green_reading`; events of task 4cf05bbf from 2026-12-30T20:53:10Z) | change: removes the cause | sfv: none (a deterministic rule in code)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 300k tokens. A reading, not a stop. Basis: judgment: SEL-339 built the readings this uses and was estimated at 0.5M; this adds one condition, an amendment and a replay.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/gate_plan.py, seldon/commands/dispatch_worktree.py, tests/test_a_block_on_mains_red_is_regated_when_the_red_files_pass.py, tests/test_a_red_shared_with_main_is_mains_and_regates_by_code.py, tests/test_a_branch_that_repairs_main_is_regated_without_a_green_main.py, docs/design/AD-034_ADDENDUM_71_a_block_on_mains_red_waits_for_the_red_files_not_for_the_whole_suite.md, docs/decisions/register/pending/, docs/evidence/repaired_red_waits_for_green/
**Premises:**
- premise: a kept branch blocked on main's red still waits for a full pass on main | check: grep -q "no passing full gate on main since the block" seldon/core/gate_plan.py

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

SEL-374 is finished. Its merge gate failed on one file, `tests/test_sel063_part_a.py`, which was main's fault, at 2026-12-30T20:53Z. SEL-385 repaired that file on main 35 minutes later. SEL-374 still waited at 02:07Z the next day, because the rule asks for a full pass on main, and the next two whole runs on a main that held the repair failed on other files. The last five whole runs on main, since the pass of 2026-12-28 21:56Z, were all red, on four different faults. Each took 67 to 90 minutes. Other branches merged meanwhile.

## What OODA-681 read

`gate_plan.main_reds` already says, file by file, whether something later on main has answered a red. Replayed over the store for every block classed `main`, the first moment it returns nothing is:

| Block | Blocked | Nothing left red on main | What happened |
|---|---|---|---|
| SEL-251 | 12-14 03:43Z | 12-14 04:28Z | re-gated by code 04:32Z, merged |
| SEL-259 | 12-15 13:04Z | 12-15 15:55Z | re-gated by code 16:03Z, red again |
| REVIEW-018 | 12-24 15:53Z | 12-24 21:24Z | re-gated by code 21:31Z, merged |
| SEL-293 | 12-24 20:05Z | 12-24 21:24Z | no re-gate by code |
| SEL-374 | 12-30 20:53Z | 12-30 21:28Z | still waiting at 02:07Z |
| SEL-384 | 12-31 01:05Z | 12-31 01:51Z | still waiting at 02:07Z |
| REVIEW-031 | 12-31 01:43Z | 12-31 01:51Z | still waiting at 02:07Z |

So the condition would have changed nothing for the older blocks that were re-gated, when merges supplied the full passes, and hours for SEL-374. A throwaway script made this table. Make it again.

ADDENDUM 63 section 4 left the rule for other blocks alone for lack of cases, and named what would settle it for `flake` and `unshared`. This task is about class `main` only.

## Part A: the red files decide

The hypothesis: a block classed `main` is also due when every file its own gate failed on, and every file main is recorded red on, has been answered on main since. The second half matters because a gate under a closure runs the closure's failed files too: a re-gate while another red stands would spend the branch's only re-gate.

1. Read `r42_due`, `main_reds`, `repairs`, `files_passed` and `regate_main_red`, then ADDENDA 38, 40 and 63. If one of them gives a reason this must not be done, stop, write the reason in the RESULT and change nothing.
2. Write the tests first, in `tests/test_a_block_on_mains_red_is_regated_when_the_red_files_pass.py`, and see the first fail: (a) the block's file is repaired by a landed branch whose gate ran it, a whole run is red on another file, and that one is then repaired too: due; (b) the same with the second file still red: waiting; (c) the block's file has not passed on main since the block: waiting; (d) a gate whose per-test rows are missing shows nothing: waiting; (e) a class `flake` or `unshared` block: as today; (f) a block already re-gated once: never again.
3. Make the change in `r42_due`. The re-gate still merges only on a gate it runs itself, and it is still the only one. The `dispatch_main_red_regated` record names which events answered which files, so a reader can check it.
4. Replay it over the stores of seldon, factory, squiddy, arnold and critical-thinking-ai, read-only, and write the table and the tool under `docs/evidence/repaired_red_waits_for_green/`. `docs/evidence/repair_waits_for_green/tools/replay.py` is a start. Say for each block whether the re-gate comes earlier, and whether any would have come at a worse moment.
5. Record it as an amendment of AD-034-R42 in ADDENDUM 71, with its register record and the prior-art verdict, in the form of ADDENDUM 63. If 71 is taken when you write it, use the next free number and say so. Name the number to watch: hours from a `main` block to its re-gate, and how many re-gates are red again.
6. Run the acceptance commands and the tests your change reaches. Do not run the whole suite.

Do not redrive SEL-374, SEL-384 or REVIEW-031: if they still wait when this merges, the next pass takes them.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_block_on_mains_red_is_regated_when_the_red_files_pass.py tests/test_a_red_shared_with_main_is_mains_and_regates_by_code.py tests/test_a_branch_that_repairs_main_is_regated_without_a_green_main.py -q -p no:cacheprovider` passes.
- `check: test -s docs/evidence/repaired_red_waits_for_green/replay.md` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.
