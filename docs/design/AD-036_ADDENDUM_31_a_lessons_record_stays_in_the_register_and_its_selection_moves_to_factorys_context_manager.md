# AD-036 ADDENDUM 31: a lesson's record stays in the register, and its selection moves to factory's context manager

**Date:** 2026-12-12. **Status:** Accepted. Decided by SEL-223R
(`cc_tasks/2026-12-12_SEL-223R_sel_223s_register_half_lands_without_its_selection_which_moves_to_factorys_context_manager.md`,
task `b74b357b`), on factory DN-029
(`factory/docs/design/2026-12-10_DN-029_the_context_manager_is_a_factory_unit_operation.md`, sections 2, 4, 5 and task 1
of section 6), whose prior-art verify passed (factory ledger event `b2cbaedb44814c7faee40c00171aabe6`).
**Number:** 31, the next free AD-036 addendum number at writing (30 is SEL-231's).
**New:** no rule.
**Amends:** AD-036 ADDENDUM 27: AD-036-R53 (amendment 31.1) and AD-036-R54 (amendment 31.2), each recorded in the
register by `seldon decision amend`. R52, R55, R56 and R57 are not amended here; where DN-029 section 5 re-homes the
work they describe, the task that builds that work amends them (DN-029 section 6, tasks 3, 4 and 9).
**Supersedes:** the home rule of ADDENDUM 27's plan
(`cc_tasks/plans/2026-12-08_SEL-185_the_record_reaches_a_session_at_the_point_of_use.md`), that each item of SEL-185's
plan is built in seldon's recall module. DN-029 section 5 names it superseded for every item; this addendum is the
seldon record of that.
**Code:** `seldon/core/decisions.py` (`APPLIES_SESSION`, `APPLIES_KINDS`, `NON_BINDING_KINDS`, `LESSON_PREFIX`,
`LESSON_CONSUMER`, `applies_to_findings`, `lesson_record`, the `lesson` branch of `validate_shape`, `render_record`'s
`applies_to` line, `bind`'s skip), `seldon/commands/decision.py` (`run_lesson`, `seldon decision lesson`),
`seldon/domain/decision_register.yaml` (`DecisionKind.lesson`, the `applies_to` slot). Taken from SEL-223's kept commit
`1b1e76a8`, less everything it added to `seldon/core/recall.py`.
**Tests:** `tests/test_sel223r_lesson_is_a_register_record.py` (5 tests; red on main `cff48f2e`,
`docs/evidence/sel223r/red.txt`; green, `docs/evidence/sel223r/green.txt`).

## 1. Why

SEL-223 built a lesson as a register record, the rule that selects a session's active lessons (`select_lessons`), and
their push into the launch prompt (`task_prompt_block`), all in seldon, as ADDENDUM 27's plan said. It was held before
it merged on the operator's word of 2026-12-09 that the context manager is a separate factory unit operation and that
seldon is not to grow for it. Factory's DN-029 decided the split:

- the record and its one write path stay in seldon, because they are the decision register's schema (AD-033);
- the selection and every push are the unit's: factory's context manager, which seldon, hooks and the Hive's answerer
  call through one configured command (`recall.context_command`, DN-029 task 4) and whose first build takes
  `select_lessons` from `1b1e76a8` (DN-029 task 3);
- seldon's existing recall (RECALL-001, R49, R50) stays in seldon until Q2's measurement (DN-029 section 3, task 8).

## 2. Prior art

Internal. DN-029 is the prior-art read for this split (its section 8 and FAC-371's evidence cite where context
selection lives in the held works: Anthropic's context engineering, ICM, MemGPT); this addendum implements it and does
not depart from it. RECALL-001's operator catch (`kind: catch`, `review_only: rationale`, numbered `CATCH-NNN` in its
home register) is the record shape a lesson follows.

### Internal

- DN-029, the operator's dictation it rests on, and the context manager's row in factory's architecture.
  - internal receipt: query "context manager unit operation" | repo factory@1c6339347c02415713221cfa25aa3f710f767fc9 | hits docs/design/2026-12-10_DN-029_the_context_manager_is_a_factory_unit_operation.md:1, docs/design/2026-12-10_DN-029_the_context_manager_is_a_factory_unit_operation.md:19, docs/2026-12-10_operator_dictation_the_context_manager_is_a_separate_unit_operation.md:1, docs/architecture.md:99

## 3. Amendments

- **Amendment 31.1, to AD-036-R53, clause "every choice of what is pushed is a rule in the recall module, tested
  there".** Every choice of what is pushed is a rule in factory's context manager, tested there (DN-029); the
  per-launch index and the reader are the unit's, and seldon's dispatcher places the reader and calls the unit through
  one configured command (`recall.context_command`). The trigger's shape is unchanged: no rule in a hook, exact keys,
  at most `top_n` lines, as facts, once per session, no model call.
- **Amendment 31.2, to AD-036-R54, clause "recall lists and pushes it".** A lesson's record, its `applies_to` keys and
  the command that writes it (`seldon decision lesson`) are seldon's, in the register; factory's context manager
  selects and pushes it (DN-029). Its consumer is that unit (`LESSON_CONSUMER`,
  `factory:scripts/context_manager.py`). Until the unit and seldon's caller are built, an accepted lesson reaches a
  session only as any other register record does, by RECALL-001's recall at filing, which reads it as a decision
  candidate; nothing in seldon selects or pushes lessons.

## 4. What this does not decide

- The selection rule itself, the per-launch index, the failure reader and the push record: the unit's first build
  (DN-029 task 3), which takes `select_lessons`, `touched_paths`, `lesson_row`, `lessons_block` and
  `retired_lessons` from `1b1e76a8` on SEL-223's kept branch `worktree-vivid-finding-star`.
- How seldon prints the unit's sections in the launch prompt: DN-029 task 4.
- Seed lessons: SEL-229, after the release, as SEL-223 ADDENDUM 01 already filed.

## 5. How it is undone

Revert the SEL-223R commit and supersede amendments 31.1 and 31.2 by a later addendum. No lesson record exists when
this lands, so no record is orphaned.
