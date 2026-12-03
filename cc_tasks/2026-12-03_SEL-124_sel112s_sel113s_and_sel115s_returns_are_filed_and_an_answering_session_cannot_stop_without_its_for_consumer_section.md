# SEL-124: SEL-112's, SEL-113's and SEL-115's returns are filed, and an answering session cannot stop without its `## For <consumer>` section

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-230 (the coordinator's check-in), on SEL-112's block `return_unfiled (merged)` at 2026-12-03T14:12:10Z, with SEL-113 and SEL-115 blocked for the same reason.
**Governing:** AD-036-R16 and R17 (an answer files its own return); SEL-052 (`HEADER_NOTHING`, "Nothing to build"); SEL-083 (`held_remedy` for `return_unfiled`: "its merge stands; file its return with `seldon cc return`, then `seldon cc complete`"); `docs/conventions/dispatched_session_protocol.md` "A task that answers another repository's filing files its return"; SEL-117 (the same landing for SEL-106).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: SEL-117 sized one RESULT section and two commands at 0.15M from SEL-106's 57,244 tokens; three such landings are about 0.45M, since each RESULT must be read to say what factory does. Part B is one check in `stations.stop_gate` and its tests, the size of SEL-112 (157,567 tokens at its Part A boundary, against a 0.45M estimate) plus a decision addendum.
**Parts:** A 0.45, B 0.55.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/stations.py, tests/test_sel124_answering_session_stops_with_its_consumer_section.py, docs/design/AD-036_ADDENDUM_25_an_answering_session_stops_only_with_its_consumer_section.md, docs/conventions/dispatched_session_protocol.md, docs/evidence/sel124/
**Premises:**
- premise: SEL-112's RESULT is on main | check: test -f cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history_RESULT.md

**Failure class:** kind:return_unfiled | seen before: 4 (seldon:SEL-106, seldon:SEL-113, seldon:SEL-115, squiddy:SQ-180) | cause: an answering session can end with no `## For <consumer>` section, because the Stop gate does not read it and the merged finish meets it only after the session is gone (record: seldon/core/stations.py:1473) | change: removes the cause

Glob and read every sibling `*SEL-124*ADDENDUM*.md`.

## Why

Three merged seldon tasks are blocked `return_unfiled (merged)`, each because its RESULT has no `## For factory`
section with a body, so the dispatcher's merged finish could not write the return (`seldon/core/returns.py`):

- SEL-112 (`d0cedd1b`), answering factory's filing `dd54e2e6` (the sweep keeps the branch, removes the tree);
- SEL-113 (`a0f91444`), answering factory's filing on the parallel opt-in record;
- SEL-115 (`c22be401`), answering factory's filing that the Network header is applied nowhere.

SEL-106 was the first (SEL-117 lands it, still proposed), and squiddy SQ-180 is blocked the same way. Five in two
days is a class. Each task file carries `**Answers:**`, and the protocol already says the RESULT holds `## For <repo>`;
two of the five were written by factory's check-in and two by SEL-105, so the cause is not one filer's wording. The
cause is that nothing reads the section while the session can still write it: the Stop gate passes, the session
ends, and the merged finish is the first reader. The merge stands in every case; a redrive would launch merged work.

## Part A: the three sections, their returns, their completion

1. Read SEL-117's task file (the same landing for SEL-106), `seldon/core/returns.py` (`consumer_section`,
   `HEADER_NOTHING`, the writer that raises `ReturnError`) and each of the three task files and RESULTs in full.
2. For each of SEL-112, SEL-113 and SEL-115, add to its RESULT a section headed `## For factory` with a body that
   states what factory does with what landed, read from that RESULT. Where factory has something to do (SEL-112's
   Follow-ups name factory's trees and SEL-114's repin), write it as steps with the candidacy headers the protocol
   allows; where it has nothing, use the `**Nothing to build:**` header with its reason. Change no other line of any
   RESULT. Commit on this branch.
3. From this worktree, run `seldon cc return <task file>` for each of the three, in task-number order. Record each
   output in this task's RESULT.
4. Then run `seldon cc complete` on each of the three task files, as `held_remedy` says. If one refuses because main's
   copy of its RESULT lacks the section until this branch merges, record the refusal verbatim and go on: the next
   check-in completes it after the merge. Do not redrive any of them.

Acceptance:
- `check: grep -q "^## For factory" cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history_RESULT.md` passes.
- `check: grep -q "^## For factory" cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so_RESULT.md` passes.
- `check: grep -q "^## For factory" cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it_RESULT.md` passes.

## Part B: an answering session cannot stop without its consumer section

1. Write the test first, in `tests/test_sel124_answering_session_stops_with_its_consumer_section.py`, in temporary
   git repositories as `tests/test_sel052_stop_gate_dirt.py` does, and see it fail on main's code:
   - a launched task whose file carries `**Answers:** <repo>:<ref>` and whose RESULT is committed with no
     `## For <repo>` section (or one with no body): the Stop gate fails, and its message names the section, the
     consumer and the protocol line, so the session writes it before it ends;
   - the same task with the section (steps, or `**Nothing to build:**` with its reason): the gate passes on this check;
   - a task with no `**Answers:**` header: the check does not apply;
   - a RESULT not yet written: the existing RESULT check is what fails, not this one.
2. In `seldon/core/stations.py` `stop_gate`, read the section with `returns.consumer_section` (the same reader the
   merged finish uses, so the two cannot disagree). Do not copy the parser.
3. Record it as `docs/design/AD-036_ADDENDUM_25_an_answering_session_stops_only_with_its_consumer_section.md`, naming
   the five instances above, and add one line to the protocol's "The RESULT's section" bullet saying the Stop gate
   refuses a stop without it.
4. Run the full suite before the RESULT.

Acceptance:
- `check: python -m pytest tests/test_sel124_answering_session_stops_with_its_consumer_section.py -q` passes.

Write `cc_tasks/2026-12-03_SEL-124_sel112s_sel113s_and_sel115s_returns_are_filed_and_an_answering_session_cannot_stop_without_its_for_consumer_section_RESULT.md`.

**Not to do:** no redrive of `d0cedd1b`, `a0f91444` or `c22be401`; no edit to factory's files by hand (the returns
are `seldon cc return`'s to write); no change to SEL-106's RESULT (SEL-117 has it) or to squiddy's SQ-180 (squiddy's
own check-in lands it); no change to how the merged finish blocks.
