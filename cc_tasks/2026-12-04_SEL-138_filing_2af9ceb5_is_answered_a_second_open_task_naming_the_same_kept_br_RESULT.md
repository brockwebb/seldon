# RESULT: SEL-138, filing 2af9ceb5 is answered: a second open task naming the same kept branch or the same superseded task is refused by name at registration

**Task:** SEL-138. **Branch:** `worktree-generic-tickling-matsumoto`.
**Commits:**
- `75ee4515`: Part A, the check, its test and the decision paragraph.
- `41bbd94f`: a file already registered is not checked (found while the suite ran; test first, red, then green).
- Then this RESULT.

**Addenda:** none (no `*SEL-138*ADDENDUM*.md` exists).

Recall used: seldon:AD-038-R13

- AD-038-R13 (`number_taken`) is the model the task names. Two things came from it: the R re-filing passes over the
  holder it re-files, and registration prints a supersede command rather than changing a predecessor's state. The
  second is why question 2 is declined.
- The SEL-090 and SEL-091 hits are the filing's own instance and became the test's fixture names. I did not read their
  RESULTs. The other hits (AD-038-R48, AD-036-R16, SEL-126, SEL-124, SEL-065) did not change the approach.

Spend: 125,395 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 3,063 s), against the 0.5M
estimate.

## Part A: one kept branch, one superseded task, one task

**Where the check is.** `seldon/core/filing.py` `work_refusal`, beside SEL-133's `plan_item_refusal`. It is called from
`seldon/commands/cc.py` `register_task_file` directly after the plan-item check, before anything is created. Every
registration path goes through `register_task_file`: `seldon cc register`, `seldon cc file`, `seldon_cc_register` and
`cc return`. A `**Kind:** filing` is not checked, the same as SEL-133.

**The refusal, `work_taken`.** A new task file is refused, naming the branch or superseded task and each holder's
number, id, state and file, when either holds:
- **Kept branch.** The file's text names a kept branch, and an open registered task in the same repository names it
  too. That task must not be the branch's own task.
  - The branch form is factory's `BRANCH_RE` (`\bworktree-[a-z]+(?:-[a-z]+){1,4}\b`), so the refusal and
    `duplicate_replay` read the same names. Config: `filings.kept_branch_pattern`.
  - A branch counts as kept when a `worktree_kept` record names it. That record's task is the branch's own task and
    never holds it. A branch nobody kept is not a key.
- **Superseded task.** The file's header block declares `**Supersedes:**` or `**Replays:**` a task that an open task
  already declares. Config: `filings.supersedes_headers`.
  - A ref is a task number (`SEL-261`), an id prefix of 8 hex or more, or a cc_tasks stem.
  - Each ref is resolved to the registered task, so different names for one task are one key. The test covers all
    three forms.

**What does not refuse:**
- A holder that is completed, verified, superseded or withdrawn (`filings.work_free_states`). `rejected` still holds,
  as in SEL-133.
- An addendum or a RESULT, which is never a holder and never checked as a filer.
- The file's own registration, and any file already registered. A pair registered before this rule re-registers as
  itself; that is the `41bbd94f` fix.
- An R re-filing of the holder (AD-038-R13).
- A file that names the holder by its number (`SEL-090`, `SEL-090R`, but not `SEL-0901`) or its 8-hex id. This is a
  deliberate second step, such as SEL-091 ADDENDUM 01's narrowing.
- A task that names no kept branch and supersedes nothing. It skips the graph and the event store entirely.

**Tests** (`tests/test_one_piece_of_work_filed_once.py`, 29):
- Readers: branch names anywhere in the text; the Supersedes/Replays header in its three ref forms; a header below the
  header block is not read; malformed settings refuse by name; a configured pattern is read.
- Registration, real Neo4j, with `worktree_kept` planted in the event store:
  - Refused: SEL-091 after SEL-090 on SEL-076's kept branch; a second superseder by number, by id and by stem; a
    longer number that only looks like the holder's (`SEL-0901`) does not exempt.
  - Registers: the branch's own task only; a branch nobody kept; a superseded, withdrawn or completed holder; addenda
    and RESULTs as holders or filers; a file naming the holder by number or by id; an R re-filing; a task naming
    nothing; re-registering the holder's own file; a pair registered before the rule; superseding another task; a
    withdrawn superseder.
  - A refusal writes nothing.

Red on `5ee02ffc` (a `git archive` copy with only the new test added, codes as literals): all five refusal tests failed
with `DID NOT RAISE`, so the second task registered. Green after.

**Checks:**
- `check: /opt/anaconda3/bin/python -m pytest tests/test_one_piece_of_work_filed_once.py tests/test_numbering.py -q -p no:cacheprovider`:
  38 passed.
- `check: test -f docs/evidence/one_piece_of_work/decision.md`: present.
- Full suite (`python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, PYTHONPATH set to
  this worktree, on `41bbd94f`): **5294 passed, 8 skipped, 0 failed, in 2,142 s.**

**Questions 2 and 3** are decided in `docs/evidence/one_piece_of_work/decision.md`:
- Question 2 is declined. Registration writes only its own task. AD-038-R13's precedent prints the supersede command
  instead. "Same session, same run" has no recorded identity at registration. A header that changes another task's
  state would turn a typo into an authority act.
- Question 3 is answered by the idempotency-key prior art: Stripe's `Idempotency-Key`, the IETF httpapi draft, Airflow's
  task instance key and Spark's task attempt id. The decision file states the one departure: a repeat is refused by
  name, not answered with the first effect.

**Decision record.** No new AD. This is AD-038-R13's refusal by name applied to two more keys, as SEL-133 applied it to
a plan item. The design and its departure from the prior art are in the decision file and in the code comment above
`WORK_TAKEN`.

**Not done:**
- The numbers-held-twice half, which is another filing's.
- No factory file was written.
- No registered header was edited.
- SEL-133's `plan_item_refusal` has the re-registration gap that `41bbd94f` closed here: a pre-rule pair is refused on
  re-registration. It is filed as Issue `ab097bf5` and was not fixed here, because the file is outside this task's
  Touches.

**Returns:** `seldon cc return <task>` filed factory FAC-265 (task `75189d49`,
`factory/cc_tasks/2026-12-04_FAC-265_filing_2af9ceb5_is_answered_a_second_open_task_naming_the_same_kept_br.md`), completed
at filing as nothing to build. Filing `2af9ceb5` stays open until this task merges (`filings_close_at_merge`).

## For factory

**Nothing to build:** seldon now refuses the second filing, and factory's count and check-in keep working unchanged.

**What `work_taken` refuses.** Registration in any seldon-registered repository refuses a new task file, before
anything is created, when either holds:
- Its text names a kept branch (`worktree-<...>`, factory's `BRANCH_RE`; kept means a `worktree_kept` record names
  it), and an open task in that repository, other than the branch's own task, already names that branch.
- Its header block's `**Supersedes:**` or `**Replays:**` names a task (by number, 8-hex id or stem) that another open
  task already declares.

Open means not completed, verified, superseded or withdrawn. The message begins `work_taken:` and names the branch or
superseded task, then each holder's number, id, state and file. A check-in that wants a deliberate second task for the
same branch names the first task by its number or id in the new file, and the new file then registers.

**For the check-in and the `duplicate_replay` count:**
- A `seldon cc file` or `cc register` that fails with `work_taken` is the duplicate this filing reported, caught at
  filing. Read the refusal text: the holder is named in it.
- `duplicate_replay` should stay as a backstop in the age watch. These pairs still reach it:
  - pairs registered before this merged (none are open today that seldon knows of);
  - pairs whose second file names the first, which is deliberate by this rule;
  - pairs where the branch was kept only after both were registered;
  - repositories whose dispatcher or registration runs an older seldon.

  After this merges, a new `duplicate_replay` interval whose second task does not name the first is a seldon defect to
  file back.
- Filing questions 2 and 3: question 2 (withdraw the first in the same step) is declined, and question 3 is answered by
  the idempotency-key prior art. Both are in `docs/evidence/one_piece_of_work/decision.md`. A superseding filer still
  runs `seldon task supersede <first> --superseded-by <second>` by hand.
