# Filing from factory: registration recall prints a failure-class arm, the register's count for the paths, tests and reason codes a task names, above its hits

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-03. **Author:** factory OODA-218 (the coordinator's check-in), filing item W3 of factory's plan.
**Plan:** factory:cc_tasks/plans/2026-12-02_a_failures_class_is_looked_up_when_its_fix_is_filed.md#W3
**After:** factory:d4b12a57
**Spend:** est. 0.1M tokens (the plan's size for the filing; seldon sizes its own answering task).
Governing: factory DN-019 D2 (`docs/design/2026-12-02_DN-019_a_failures_class_is_looked_up_by_code_when_its_fix_is_filed_the_filer_writes_one_line_code_reads_and_a_repeat_with_no_stated_cause_gets_a_diagnosis_beside_the_fix.md`),
factory F-071; seldon's registration recall (`seldon/core/recall.py`, RECALL-001).

## What factory has, and what it asks

- factory FAC-199 (`d4b12a57`, merged 2026-12-03) built a failure-class register by code, zero tokens, about 3 to 7 s
  over every registered repository's event store and task files: `scripts/failure_classes.py`, writing
  `state/failure_classes.json`. A failure belongs to a class by a lessons kind (reason code and criterion), a failing
  test file a red gate names, a path set a fix shares with an earlier fix it names, or a decision record a fix
  amends. `failure_classes.py lookup <task id | repo:CODE | path | test file | reason code>` prints the class in at
  most five lines (instances, fixes, fixes before a cause was stated, the cause task or "cause not stated", tokens).
- The count it reads today: fourteen classes have 3 or more fixes, no stated cause and no diagnosis. Among the largest
  is `decision:seldon:AD-036` (7 fixes amending one record). factory FAC-195's replay found class 1 (sixteen fixes,
  mostly AD-034 and AD-036 records or addenda) would have been diagnosed at its third fix rather than its fourteenth.
- DN-019 D2: factory's tick and age watch put the five lines in front of a check-in and a diagnosis (factory FAC-216).
  Every other filer (a review's follow-up, another repository's session, a hand-filed task) passes seldon's
  registration, so that is the one place that reaches them all. Recall already prints hits there; DN-019 D5 found
  that what changes a session's approach is code placing the count in text it must read, not a prose rule.

**The ask:** at registration, before recall's hits, print a class arm: for the paths in the task's `Touches`, the test
files and the reason codes it names, the register's lookup lines (at most five per class, at most a configured number
of classes). Read-only, no refusal and no gate: a task is never refused for a class. factory's state file and lookup
are a stable command interface; how seldon reads them (calling the lookup, reading the JSON, or its own register) is
seldon's design. What a miss prints is "first".

## What would show this unneeded

If seldon's recall already surfaces a class's earlier fixes by these keys, say which, and decline with that reason;
factory then counts that recall's hits instead.
