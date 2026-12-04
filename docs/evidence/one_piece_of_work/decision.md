# SEL-138: one piece of work, filed once (factory filing 2af9ceb5)

**Date:** 2026-12-04. **Task:** `cc_tasks/2026-12-04_SEL-138_filing_2af9ceb5_is_answered_a_second_open_task_naming_the_same_kept_br.md`.

## What was built (the filing's question 1)

Registration refuses, before anything is created, a task file that names a kept branch, or declares in its header
block (`**Supersedes:**` or `**Replays:**`) a task it supersedes, when an open registered task of the same repository
already names that branch or declares that task. The code is `work_taken`; the message names the branch or the
superseded task (its number and id when it resolves) and each holder's number, id, state and file. The check is
`seldon/core/filing.py` `work_refusal`, called from `seldon/commands/cc.py` `register_task_file` directly after
SEL-133's `plan_item_refusal` and with the same holder rule (addenda and RESULTs are never holders nor checked as
filers; the file's own registration is not a holder; an R re-filing passes over the holder it re-files).

- A branch is **kept** when a `worktree_kept` record names it; that record's task is the branch's **own** task and never
  holds it. A branch name nobody kept is not a key. The branch form is factory's `BRANCH_RE`
  (`filings.kept_branch_pattern`), so the refusal and factory's `duplicate_replay` read one set of names.
- **Open** is any state outside `filings.work_free_states` (default `completed`, `verified`, `superseded`,
  `withdrawn`; `rejected` still holds, as in SEL-133).
- A file that names a holder by its number (`SEL-090`, `SEL-090R`; not `SEL-0901`) or its 8-hex id registers over it:
  a deliberate second step (SEL-091 ADDENDUM 01's narrowing) stays possible by naming the other task.
- A file already registered is not checked: a pair registered before this rule re-registers as itself.

Red on `5ee02ffc` (a `git archive` copy with only the new test added; refusal codes as literals): all five refusal
tests `DID NOT RAISE`, i.e. the second task registered. Green after: `tests/test_one_piece_of_work_filed_once.py`
29 passed; with `tests/test_numbering.py`, the acceptance check, 38 passed.

## Question 2: a supersede by the same session in the same run withdraws the first

**Declined.** Registration writes only the task it registers. Its one precedent for a predecessor is AD-038-R13's R
re-filing, and there it prints the `seldon task supersede <id> --superseded-by <new> --reason ...` line instead of
changing the predecessor's state; this follows it. Three reasons. (a) "Same session, same run" has no recorded
identity at registration: `session_id` is often absent (CLI and hand registrations), so the condition would be a guess.
(b) A header that changes another task's state turns a typo in `**Supersedes:**` into the silent closing of live work,
which is an authority act (AD-028) that registration should not take on a header's say-so. (c) The duplication the
filing saw is now refused at the second filing unless the second names the first, and a filer who names the first has
seen it and can supersede it with the one existing command. It is not the supersede path's few lines; nothing is
planned.

## Question 3: the published practice

Answered by the prior art the task names, which this implements: an **idempotency key** per piece of work, one key
and one effect (Stripe's API `Idempotency-Key` and the IETF httpapi draft `draft-ietf-httpapi-idempotency-key-header`;
Airflow's task instance key `(dag_id, task_id, run_id, map_index)` and Spark's task attempt id). Registration now keys
a task by four such keys: its number (AD-038-R13, `number_taken`), its plan item (SEL-133, `plan_item_taken`), and,
here, the kept branch it replays and the task it supersedes (`work_taken`). Departure from the prior art, stated: an
idempotency key returns the first effect on a repeat; here the repeat is refused by name instead, because two task
files are two authored documents, not one retried request, and the author has to choose which survives.
Factory's after-the-fact detector of the same pair, `duplicate_replay` (factory `scripts/silent_intervals.py`,
FAC-163), is the same reading moved from detection to refusal at filing.
