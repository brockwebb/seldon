# AD-034 ADDENDUM 17: a check that cannot fail is no evidence, a refused scheduled run rings, and R41 reads the dispatcher's own blocks and records the merge's evidence

**Date:** 2026-11-29. **Status:** Accepted. Implemented by SEL-070
(`cc_tasks/2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say.md`),
from REVIEW-002's findings F-06, F-07, F-08 and F-10
(`docs/reviews/2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0/review.md`).
**Amends:** AD-034-R26 (what a Stop gate's check proves), R38 (a configuration error of the scheduled run), R41 (whose
blocks it reads, and the merge's record).
**Code:** `seldon/commands/dispatch_worktree.py` (`evidential_check`, `gate_evidence`'s caller); `seldon/commands/
dispatch.py` (`_gate_reading`); `seldon/core/dispatch.py` (`load_evidential_checks`); `seldon/commands/dispatch_gate.py`
(`maybe_run`, `_refused_streak`, `REFUSED_SCHEDULED_CHECKOUT`); `seldon/core/completion_gate.py` (`r41_held`,
`merge_completion`, `guard`); `seldon/domain/research.yaml` (`completion_evidence`); `seldon.yaml`
(`dispatch.evidential_checks`).
**Tests:** `tests/test_sel070_part_a.py`, `tests/test_sel070_part_b.py` (each red at this task's base, `2eb32d4`);
`tests/test_sel058_hazbrief_filings.py`'s `_block` fixture now records the launch the round's block follows.

## 1. Evidence

1. **F-10. A check was evidence by default.** SEL-062 excluded one form, `test -f <own RESULT>`. `true`, `echo ok`,
   `ls <own RESULT>` and `<anything> || true` still counted as merge evidence, though none can fail.
2. **F-06. One leftover checkout stopped every scheduled run in silence.** `_clear` refuses a scheduled checkout its
   marker does not claim (`GateConfigError`), and `maybe_run` printed that on stderr only, every pass, with no event
   and no streak; R41 completions then failed for want of a full gate of main, far from the cause.
3. **F-07. R41 held a task a person blocked.** `blocked_since_launch` compared the block with a launch at `-1` when
   there was none, and `r41_completion` held any task blocked now, so a task blocked for an external reason in a
   project with a dispatch block needed a full gate of main or `--ungated`.
4. **F-08. The merge's completion recorded nothing.** `guard` returned `{}` for `by: merge` without reading the
   evidence it was passed, so the chain from a completed task to its gate ran only through the finish event.

## 2. Prior art

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory and unverified.

### External

- **A test that cannot fail kills no mutant.** DeMillo, Lipton and Sayward, "Hints on Test Data Selection" (IEEE
  Computer, 1978): a test's adequacy is what faults it can detect. A constant command detects none.
- **Fail-safe defaults** (Saltzer and Schroeder 1975), R26's own: an absent check denies. A project that declares
  what proves its work (`dispatch.evidential_checks`) moves to an allowlist, the fully fail-safe form.
- **Guard conditions on transitions** (OMG SysML v2, UML statecharts), R41's own: the guard reads the state the
  transition's own rule is about, here the dispatcher's launch.

### Internal

- AD-034 ADDENDUM 15 (R26, R38, R39 and R41 as amended, SEL-062): the rulings amended here.
- SEL-022's standing streak (`_standing_streak`): the alarm `api_key_present` and `lease_held` already ring through.

## 3. Rulings

- **Amends AD-034-R26: A branch shall merge only on recorded evidence that a gate passed for its tip (a declared pass record, the round's re-gate, a kept branch's regate, or a Stop gate that ran an evidential check: in a project declaring `dispatch.evidential_checks`, a check whose command matches one of its patterns and can fail; otherwise any check that can fail, which excludes one made only of constant commands, one ending `|| <constant>` and one that only reads the task's own RESULT); with none the round shall run the project's gate command, and with no gate command the task shall be blocked ungated.**
  F-10. The default is not inverted for every project: a project with no gate command would block `ungated` every
  merge whose checks match no pattern. A project opts in by declaring its patterns; seldon declares its own.
- **Amends AD-034-R38: Where a project declares slices, its full suite runs on main on a schedule, not on a task's change: the dispatcher's pass runs `dispatch.gate_command` in a detached checkout of main's head (call site `scheduled`, one `gate_run` record) when `dispatch.gate.full_every_s` has passed since the newest full gate on record, on a pass with no session in flight and nothing eligible to launch, and before a launch once `dispatch.gate.full_overdue_s` has passed; `seldon gate main` runs it by hand; `seldon dispatch status` shows the newest full gate's time and age against both thresholds; the pass's call never raises; an error other than a busy checkout or a configuration error is recorded as `gate_scheduled_error` and printed, and a configuration error (a checkout the scheduled run did not create) is recorded once per episode as `gate_scheduled_error` with `refused: true` and counted in the stuck streak until a scheduled run starts. The cadence never promotes a task's gate.**
  F-06. The streak rings once at its threshold (`dispatch_stuck`, `notify`), as every standing condition does.
- **Amends AD-034-R41: A ResearchTask the dispatcher launched and blocked (blocked now, or blocked after its newest launch) moves into `completed` only through a guard on that transition, met by every path (`seldon cc complete` and the MCP `seldon_cc_complete`, `seldon task close` and `seldon_task_close`, `seldon task update`, any walk): it passes on a passing, clean, full `gate_run` record of the tree the dispatch branch holds at that moment (a scheduled run, `seldon gate main`, or a full `seldon gate run` there) when the task's own dispatch branch on record has every commit's patch on that branch (`git cherry`), and records that record's id on the task as `completion_gate`; otherwise it refuses as `blocked_ungated` (no evidence) or `branch_not_on_main` (naming the branch and its unmerged commits) and writes nothing. The dispatcher's own completion after a merge passes only with that merge's R26 evidence and records its source on the task as `completion_evidence`, and its record's id as `completion_gate` when it names one. The operator's `seldon cc complete --ungated "<reason>"` completes it anyway and records the reason on the task as `completed_ungated`. A project with no dispatch block has no gate to require.**
  F-07 and F-08. "Launched" is read from the event store (a `dispatch_launched` for the task), not from the block's
  actor: a block is recorded by whatever command wrote it, and the launch is the dispatcher's own record.

## 4. What this does not change

- A project with no `dispatch.evidential_checks` loses only the constant and own-RESULT checks as evidence.
- R39's closure, R42's redrive and every refusal text of R41 other than the narrowing above.
