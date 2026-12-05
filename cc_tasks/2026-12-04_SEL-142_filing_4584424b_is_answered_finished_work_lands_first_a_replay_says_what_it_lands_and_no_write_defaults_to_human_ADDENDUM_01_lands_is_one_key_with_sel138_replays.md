# ADDENDUM 01 to 2026-12-04_SEL-142_filing_4584424b_is_answered_finished_work_lands_first_a_replay_says_what_it_lands_and_no_write_defaults_to_human: the `**Lands:**` header is one key with SEL-138's `**Replays:**`, and Part B's refusal sits in `work_refusal`

**Author:** OODA knowledge source on e087940f (AD-038-R16)

SEL-138 (task e087940f, RESULT `cc_tasks/2026-12-04_SEL-138_filing_2af9ceb5_is_answered_a_second_open_task_naming_the_same_kept_br_RESULT.md`)
landed the rule this task was told to reuse, and it already reads a header that means what Part B's `**Lands:**`
means. This addendum makes Part B reuse it rather than add a second reading of the same fact.

## What SEL-138 made true (read at HEAD)

- `seldon/core/filing.py` `work_refusal`, called from `seldon/commands/cc.py` `register_task_file` directly after
  `plan_item_refusal`, on every registration path (`cc register`, `cc file`, `seldon_cc_register`, `cc return`).
- "Names a kept branch" is `filings.kept_branch_pattern` (default factory's `BRANCH_RE`), and a branch is kept when a
  `worktree_kept` record names it; that record's task is the branch's own task and never a holder.
- The header block's `**Supersedes:**` and `**Replays:**` (`SUPERSEDES_HEADERS_DEFAULT`, config
  `filings.supersedes_headers`) name a task by number, 8-hex id or stem, resolved to the registered task; a second
  open task declaring the same one is refused `work_taken`.

## Amendments to Part B

1. **One header, one key.** A replay's "what it lands" is the task named by `**Replays:**` today. Part B either
   (a) uses `**Replays:**` as the lands header, or (b) keeps `**Lands:**` and adds `Lands` to
   `SUPERSEDES_HEADERS_DEFAULT`, so that two open tasks landing the same blocked task are refused `work_taken` exactly
   as two replays are. Record which, and why, in `docs/evidence/finished_work_first/decision.md`. Do not add a header
   that `work_refusal` does not read; that would reopen filing 2af9ceb5's duplicate through a new word. The
   `## For factory` section names the one header form factory's filers write.
2. **Ref resolution is SEL-138's.** Resolve the lands header's ref with the same resolver `work_refusal` uses (number,
   8-hex id, stem); do not write a second one.
3. **The "lands header naming no blocked task" refusal** goes in `seldon/core/filing.py` on the `work_refusal` path,
   so `register_task_file` (in `seldon/commands/cc.py`, outside this task's Touches) needs no change and the refusal
   runs before anything is created, as `work_taken` does. If it cannot be done without editing `cc.py`, say so in the
   RESULT rather than widening the change silently.
4. **Add to `tests/test_replay_says_what_it_lands.py`:** a replay carrying the lands header to a blocked task with a
   kept branch registers (the blocked task is the branch's own task, not a holder); a second open task landing the
   same blocked task by any ref form is refused `work_taken`; the existing
   `tests/test_one_piece_of_work_filed_once.py` still passes (add it to the Part B check run in the RESULT).

Part A's "a task carrying Part B's lands edge" reads the edge Part B records; nothing else in Parts A or C changes.
