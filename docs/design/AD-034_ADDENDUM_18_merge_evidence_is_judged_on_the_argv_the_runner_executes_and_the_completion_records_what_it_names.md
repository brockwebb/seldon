# AD-034 ADDENDUM 18: merge evidence is judged on the argv the runner executes, only a passing check counts, and the merge's completion records which record it names

**Date:** 2026-11-29. **Status:** Accepted. Implemented by SEL-072
(`cc_tasks/2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings.md`),
from REVIEW-003's findings F-01, F-02, F-09, F-12 and F-15
(`docs/reviews/2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c/review.md`).
**Amends:** AD-034-R26 (what a Stop gate's check proves), R41 (what the dispatcher's merge completion accepts and
records).
**Code:** `seldon/commands/dispatch_worktree.py` (`executed_command`, `evidential_check`, `gate_evidence`, the merge
round); `seldon/commands/dispatch.py` (`_gate_reading`); `seldon/core/completion_gate.py` (`EVIDENCE_SOURCES`,
`evidence_refusal`, `merge_completion`); `seldon/core/dispatch.py` (`load_evidential_checks`); `seldon/domain/
research.yaml` (`completion_gate_kind`); `seldon.yaml` (`dispatch.evidential_checks`).
**Tests:** `tests/test_sel072_part_a.py`, `tests/test_sel072_part_b.py` (each red at its own commit before the fix).

## 1. Evidence

1. **F-01. The classifier modelled a shell the runner never starts.** `stations.check_argv` runs a check as argv
   (`shlex.split`, no shell), so `true && pytest tests/` runs `true` with three arguments and exits 0; ADDENDUM 17's
   classifier split it on `&&` and counted it. The declared patterns were `re.search` over the raw text, so
   `grep -q pytest <RESULT>` and `seldon gate plan` (prints a plan, exits 0) counted in seldon. SEL-070's tests checked
   the classifier only against its own model.
2. **F-02. A check that never ran counted.** `_gate_reading` counted evidential commands without reading their outcome,
   and `stop_gate` lets an `unrunnable` check pass, so a gate whose only check never ran was merge evidence.
3. **F-09. The completion's refusal came after the fast-forward.** `merge_completion` refused inside
   `walk_to_completed`, after main had the code; the task would be left `in_progress` and the worktree and push skipped.
4. **F-12, F-15. The completion took any source and recorded an id of unknown kind.** Any truthy `source` passed;
   `completion_gate` held a `gate_run` event's id, a `regate_id`, or nothing (a Stop gate's completion), under one name.

## 2. Prior art

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory and unverified.

### External

- **Mutation testing** (DeMillo, Lipton and Sayward, "Hints on Test Data Selection", IEEE Computer, 1978): a check is
  adequate by the faults it detects. `tests/test_sel072_part_a.py` plants the fault (a tree whose test fails) and runs
  every classified command through the real runner: one classified evidence never passes there.
- **POSIX `exec` semantics** (IEEE Std 1003.1, `exec`; the Shell Command Language's lists apply only to a shell):
  with no shell, `&&`, `||` and `;` are argv words. What is classified is the argv executed.
- **Fail-safe defaults** (Saltzer and Schroeder 1975), R26's own: inside `sh -c` only an `&&` chain is read as
  evidence; any other list is not, so the merge runs the project's gate instead.
- **Guard conditions checked before the effect** (UML/SysML transition guards): the merge round asks the completion's
  guard before the fast-forward, the effect that cannot be undone by refusing.

### Internal

- AD-034 ADDENDUM 17 (R26 and R41 as amended, SEL-070): the rulings amended here.

## 3. Rulings

- **Amends AD-034-R26: A branch shall merge only on recorded evidence that a gate passed for its tip (a declared pass record, the round's re-gate, a kept branch's regate, or a Stop gate that ran and passed an evidential check); a check is judged on the argv its runner executes (no shell: `env`, `python -m` and `dotenv run` read through; a `sh -c` string read as a shell list, of which only an `&&` chain can be evidence): in a project declaring `dispatch.evidential_checks`, a check whose executed command a pattern matches at its start and that can fail; otherwise any check that can fail, which excludes one running only a constant program and one that only reads the task's own RESULT; a check recorded `unrunnable` is never evidence; with none the round shall run the project's gate command, and with no gate command the task shall be blocked ungated.**
  F-01 and F-02. seldon's own patterns now name `pytest` and `seldon gate run|verify`.
- **Amends AD-034-R41: A ResearchTask the dispatcher launched and blocked (blocked now, or blocked after its newest launch) moves into `completed` only through a guard on that transition, met by every path (`seldon cc complete` and the MCP `seldon_cc_complete`, `seldon task close` and `seldon_task_close`, `seldon task update`, any walk): it passes on a passing, clean, full `gate_run` record of the tree the dispatch branch holds at that moment (a scheduled run, `seldon gate main`, or a full `seldon gate run` there) when the task's own dispatch branch on record has every commit's patch on that branch (`git cherry`), and records that record's id on the task as `completion_gate`; otherwise it refuses as `blocked_ungated` (no evidence) or `branch_not_on_main` (naming the branch and its unmerged commits) and writes nothing. The dispatcher's own completion after a merge passes only with that merge's R26 evidence, of a source the merge round produces and naming the record that source refers to, and records its source as `completion_evidence`, the record's id as `completion_gate` and the record's kind as `completion_gate_kind` (`gate_run`, `regate`, `ledger_commit` or `stop_gate`); the merge round asks the same of its evidence before the fast-forward, and evidence it cannot record is no evidence. The operator's `seldon cc complete --ungated "<reason>"` completes it anyway and records the reason on the task as `completed_ungated`. A project with no dispatch block has no gate to require.**
  F-09, F-12 and F-15. A Stop gate's reading names its `stop_gate` event; one recorded before SEL-072 names none, so a
  kept branch finished before this ruling merges on the project's gate rather than on that reading.

## 4. What this does not change

- A project with no `dispatch.evidential_checks` loses, beyond ADDENDUM 17's, only checks whose program is constant
  as executed (`true && pytest` now among them) and readers of its own RESULT past their pattern (`grep -q x <RESULT>`).
- R39's closure, R42's redrive, the `seldon cc complete` path of R41.
