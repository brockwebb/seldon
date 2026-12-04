# RESULT: SEL-133, filing 35f96767 is answered: a second task for a filed plan item is refused by name, and how a plan's items become graph content is decided

**Task:** SEL-133. **Branch:** `worktree-squishy-enchanting-stallman`.
**Commits:** `ad89d75a` (Part A: the check, its call, its test), `2641a2c2` (Part B: the addendum, its register
record, the evidence and its script), then this RESULT.
**Addenda:** none (no `*SEL-133*ADDENDUM*.md` exists).
**Answers:** seldon:2026-12-02_filing_from_factory_a_plans_items_and_their_edges_cannot_be_recorded_before_they_are_tasks

Recall used: seldon:AD-038-R13, seldon:AD-029, seldon:2026-12-01_SEL-093_exclusivity_is_derived_from_measured_write_sets_and_a_precedes_edge_says_its_kind_the_design_from_factory_dn012_RESULT, seldon:2026-12-03_SEL-124_sel112s_sel113s_and_sel115s_returns_are_filed_and_an_answering_session_cannot_stop_without_its_for_consumer_section_RESULT

- **AD-038-R13** gave Part A its form: a refusal by name at the point of insert, with no reservation. It also gave
  the one exception. An R re-filing registers over an open holder of its own number, because
  `task supersede --superseded-by` needs the new task's id first. Without that exception, Part A would have blocked
  every re-filing of a plan task.
- **AD-029** settled two things. A `rejected` holder still holds its item (AD-029 §3 keeps a rejected predecessor
  unsatisfied). Question (3) is declined because AD-029 §5 allows one computation of "ready", and factory's tick
  already does it.
- **SEL-093 (AD-034-R48)** gave question (1) its item-to-item edge: a Waits-on cell becomes a kinded `precedes` edge
  through `**After:**` once both ends are tasks.
- **SEL-124** is why the `## For factory` section has a body.
- SEL-090, SEL-091, SEL-126 and AD-038-R48 did not change the approach. SEL-090 and SEL-091 are the filing's
  instance. AD-038-R48 is honoured: no registered header was edited.

Spend: 168,254 tokens at the Part B boundary (`seldon dispatch part-complete --part B`, wall 1,028 s); Part A's boundary
was 117,962 tokens (wall 327 s); against the 0.6M estimate.

## Part A: a second task for one plan item is refused by name

**Where the check lives.** It does **not** sit in `filing.py` beside `number_taken`. `number_taken` is computed in
`seldon/core/numbering.py` (`registration_refusal`) and raised in `seldon/commands/cc.py` (`_register_task_file`).
- The new check is `seldon/core/filing.py` `plan_item_refusal`, as `Touches` named.
- It is called from `seldon/commands/cc.py`, immediately after the `number_taken` raise and before anything is
  created.
- `cc.py` is therefore an **undeclared write**: 11 added lines. The dispatcher records undeclared writes as an
  audit, not a refusal (`dispatch_worktree._undeclared`).

**What it does** (`filing.py`: `PlanItem`, `plan_item_of`, `home_name`, `plan_item_refusal`):
- **The header.** The `**Plan:** [<repository>:]<path>#<item>` line is read from the header block: before the first
  `## `, at most 4,000 characters, which is factory's `plans.yaml` `header_chars`.
- **Comparison.** References are compared on the full reference. A `<repository>:` that names this repository (its
  primary checkout's directory name, the portfolio registry's key) is the bare reference.
- **Holders.**
  - A holder is a registered ResearchTask of this repository whose file names the same item, other than the file
    being registered.
  - Its state must be neither `superseded` nor `withdrawn` (`PLAN_FREE_STATES`).
  - Addenda and RESULTs are never holders. They are also never checked as filers.
  - A holder's file is read in the registering checkout. A holder whose file is absent there carries no header,
    which is how factory's `header_filings` reads it too.
- **Refusal.** `plan_item_taken: plan item <ref> is already filed as <token> <id8> (<state>, <file>)`. It names the
  remedies: supersede or withdraw that task, re-file it as `<token>R<n>`, or amend the plan with a new item.
- **Exception.** An R re-filing of the holder's own number registers over an open holder, as AD-038-R13 allows.
- **Malformed header.** A `**Plan:**` line that does not parse refuses `plan_header_unparsable`, quoting the
  grammar.
- **Filings.** A filing (`**Kind:** filing`) is not checked, because AD-036-R17 reads no other header of a filing.
- **Configuration.** The grammar and header length can be overridden with `filings.plan_header_pattern` and
  `filings.plan_header_chars`. The defaults are named constants.

**Tests:** `tests/test_plan_item_filed_once.py`, 17 tests.
- **Grammar (unit tests):**
  - bare, cross-repository and padded headers;
  - own-repository prefix equals bare;
  - no header;
  - a `**Plan:**` line below the header block;
  - unparsable header.
- **Registration (Neo4j):**
  - a second task for a filed item is refused, naming the holder's number and id8, and nothing is created;
  - another item of the same plan registers;
  - another repository's plan is compared on the full reference (`factory:<p>#W3` and `<p>#W3` are different
    items; the same `factory:` reference is refused);
  - a superseded or withdrawn holder frees the item (parametrised);
  - an R re-filing over an open holder registers;
  - a task with no header is unchanged;
  - re-registering the holder's own file returns `existing`;
  - an addendum or a RESULT is never a holder;
  - an unparsable header refuses.

**Red first:** before any code, the first test failed (`plan_item_of` missing). With `filing.py` in place and the
`cc.py` call reverted, 3 registration tests failed:
- the second-task refusal;
- the cross-repository refusal;
- the unparsable-header refusal.

With the call restored, all 17 pass.

**Checks:**
- `check: /opt/anaconda3/bin/python -m pytest tests/test_plan_item_filed_once.py tests/test_numbering.py -q -p no:cacheprovider`
  passes, run under `python -m dotenv -f .env run --`. Note that `tests/test_numbering.py` is the paper
  figure-numbering suite. The task-number tests are `tests/test_num001r_*.py` and
  `tests/test_default_name_keeps_the_task_token.py`, and those pass too.
- The 49 test files that register task files, plus the new file: 965 passed, 6 skipped (`-n 6`, 376 s).
- The pyflakes gate (`test_sel081`/`test_sel077` lint tests) passes.
- Full suite: `python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`: 5,240 passed, 8 skipped, 0 failed, in 2,269 s (37 min 49 s), on the Part B commit.

## Part B: the filing's four questions are decided

Written as `docs/design/AD-029_ADDENDUM_plan_items.md`, at the path the task gave. **`seldon verify` does not require
a numbered addendum name.** Its two failures are not this task's:
- `File hashes`: three files this branch did not touch.
- `Governed docs`: 592 never catalogued.

Its `Decision register` check passes, with `seldon:AD-029-R1 accept` pending, to be numbered at merge.

The commit gate refused the first commit because the labelled rule `AD-029-R1` had no register record (AD-033-R2).
It was written with `seldon decision accept --from ... --decided-by cc:bb7faf2b`:
`docs/decisions/register/pending/00001_0445ff764b449b2b_seldon-ad-029-r1_accept.yaml`. That file is an undeclared
write too.

1. **Items before tasks.** An item is neither a pre-`proposed` ResearchTask nor an artifact of its own. It stays the
   plan file's row, read by its parser. An item-to-item edge is the Waits-on cell, and it becomes a kinded
   `precedes` edge through `**After:**` once both ends are tasks.
   - Adopted: Make's description file, Oozie's definition and Airflow's DAG file (the owner writes a file and the
     scheduler parses it; the run record holds instances); AD-013 ADDENDUM 02.
   - Departed from: JES3's held job, because a held state would make every task reader re-decide what a task is.
   - Deferred: a derived node, if seldon ever reads plans itself.
2. **The link from item to task** is the `**Plan:**` header, built in Part A.
   - Declined: `seldon cc file --plan-item`. It would be a second way to write the key.
   - Prior art: idempotency keys, and AD-038-R13.
   - Fan-out items, such as the book's W7: each instance's key is its own amendment row, as with Airflow's dynamic
     task mapping and its `map_index`.
3. **Ready items in `seldon go` and the portfolio brief: declined.** Factory's tick already computes them from the
   whole plan grammar (DN-017 D4). A second computation in seldon would drift from it (AD-029 §5). This reopens if a
   reader other than the tick needs ready items. The build would then adopt factory's parser as a shared module, not
   re-implement it.
4. **Amendments.** An added item is an amendment row whose Origin names where it came from. The plan file's git
   history dates it. Nothing is built.
   - Adopted: Plan-and-Act, LLMCompiler and CAID replanning, and Shake recording what was discovered.
   - Departed from: Oozie's fixed DAG.

Neither (3) nor (4) is built. Neither needs code beyond Part A.

**Evidence:** `docs/evidence/plan_items/how_many_plan_headers.md`, produced by
`docs/evidence/plan_items/count_plan_headers.py`, whose command is in the file.
- 12 task files carry a parsable header across the nine registered repositories: critical-thinking-ai 8, factory
  3, seldon 1. Seldon's one is a filing.
- 1 item is named by two task files: critical-thinking-ai `cc_tasks/plans/2026-12-02_the_book.md#W7`, by CTAI-065
  and CTAI-066.
- No header line fails to parse.

`check: test -f docs/evidence/plan_items/how_many_plan_headers.md` passes.

## Limits and observations

- **The book's W7 would be refused today.** CTAI-066 wrote its own amendment row W13 (Filed as CTAI-066), but its
  header names W7, "the item the pair belongs to". With Part A merged and running in critical-thinking-ai, that
  registration would refuse, naming CTAI-065. The form that registers is `#W13`. This is the one behaviour change a
  consumer will meet, and it is in the For factory section.
- **One repository's graph only.** One item filed into two different repositories is not refused by either
  registration. Factory's `plans.filings` sees both.
- **A `rejected` holder still holds its item.** This follows the task's words (only `superseded` and `withdrawn`
  free an item) and AD-029 §3.
- **Cost.** A registration without a `**Plan:**` header does no extra work. One with a header reads every live
  task's file once, at most 4,000 characters each.

## For factory

**What landed, and what factory's tick and `scripts/plans.py` do with it.**

1. **Registration now refuses a second task for one plan item** (`plan_item_taken`, AD-029-R1) in every repository
   that runs this seldon. The key is the `**Plan:**` header factory already writes. `plans.py`'s
   `plan_header_pattern` is a subset of seldon's grammar, so every header factory's parser accepts, seldon accepts.
   No factory change is needed for this to work.
2. **The check-in template for a fan-out item has to change.** When a check-in files a later instance of an item
   that already has a filing (W7's second and later pairs), the task's header must name the instance's amendment row
   (`#W13`), not the parent item (`#W7`). The amendment row can still be written by the filed task itself, as
   CTAI-066 did, because registration reads only the header and not the plan. If the template keeps writing the
   parent item, the registration is refused, naming the earlier pair's task.
3. **Factory's parser stays the reader.** Seldon does not read plan files and will not list ready items in
   `seldon go` (question 3, declined). The tick's `plan_ready` remains the one computation of ready. If a reader
   other than the tick ever needs ready items, the expected path is for `plans.py`'s grammar to become a module
   seldon imports, not a second parser.
4. **One case only factory can see.** An item filed into two different repositories, for example
   `factory:<plan>#W3` registered in both seldon and squiddy, is not refused by either, because each registration
   reads its own graph. `plans.filings` already lists both refs. The tick could raise an item with filings in two
   repositories as a change. That is factory's to decide.
