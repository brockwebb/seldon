# AD-037 ADDENDUM 17: a task names the seldon change it needs, and only a pass whose release holds it launches it

**Date:** 2026-12-13. **Status:** Accepted. Implemented by SEL-236
(`cc_tasks/2026-12-13_SEL-236_a_task_that_depends_on_a_seldon_change_is_launched_on_a_release_that_h.md`, Part A).
It answers factory's filing `a12f8f81`
(`cc_tasks/2026-12-10_filing_from_factory_a_sessions_seldon_runs_its_launch_release_so_a_step_merged_after_reports_ok_and_does_nothing.md`).
**Reads, does not amend:** AD-037-R26 (a process runs the release it started with until it exits; a session is handed
its pass's release by name), R33 and R34 (a pinned repository's own link, moved by its trial or by hand), R35 (a
pinned repository whose configuration its release cannot read moves to `current`). One new ruling, AD-037-R37.
**Code:** `seldon/release.py` (`launch_release`, `holds`); `seldon/commands/dispatch.py` (`HEADER_NEEDS_SELDON`,
`parse_needs_seldon`, `merged_commit_of`, `release_holds_change`, `_current_hint`, and its call in `evaluate_queue`);
`seldon/core/dispatch.py` (`REFUSAL_REASONS`, `first_refusal_reason`: `release_lacks_change`).
**Tests:** `tests/test_a_task_runs_on_a_release_that_holds_its_change.py`.
**Evidence:** `docs/evidence/release_holds_its_change/` (the red run before the change).

## 1. What happened

aacps-ai-policy AP-13 (task `58bf8c46`) was launched with `SELDON_RELEASE=f0db82cb...`, a release built at
2026-12-09T23:42:53Z, before SEL-212 merged. Its task told it to run `seldon project new .` to add SEL-212's tracked
`.DS_Store` rule. The command ran the session's release (R26 hands the session its pass's release by name), which has
no such step: it printed `ignore ok`, exited 0 and wrote nothing. Named with `current` (`cad05a33`), the same command
wrote the rule. Factory then amended FAC-370 (ADDENDUM 01) to have its session read `RELEASE.json` itself before the
step. The task authors read `seldon.core.project_new` in seldon's primary checkout, which is not the code a session's
`seldon` command runs.

The cause is not the release pin. R26 is right that a pass and everything it starts run one commit. The gap is that a
task had no way to say which seldon commit it needs, so nothing could compare that with the release its session would
get.

## 2. Options, and why this one

The filing names two: (a) the task states a minimum release and its session checks it; (b) the dispatcher refuses or
re-pins a pass whose task names a seldon commit newer than its release.

**Chosen: (b), as a refusal at candidacy, never a re-pin.** A task names the change in its header block:

    **Needs seldon:** <ref>[, <ref>...]

Each ref is a seldon commit (7 to 40 hex digits) or a seldon task id (`SEL-212`). A task id resolves to the merge commit
seldon's dispatcher recorded for it: the newest `dispatch_finished` in seldon's store whose `outcome` is `merged` or
`breaker_tripped_merged` and whose task file is `<date>_<id>_...`, read from its `merge.commit`. A parenthesis after a
ref is prose. At every evaluation (the one stage, `evaluate_queue`, that both passes, the lane's look and the status
views run, AD-038-R46), a candidate carrying the header gets criterion **c20**. It holds when every ref resolves to a
commit that the release the pass would hand its session contains (`git merge-base --is-ancestor`, read in the release's
source checkout). Otherwise the task is not launched. Its refusal reason is `release_lacks_change`, and `message` says
which ref, which release and why. When `current` already holds the change, the message also says how this repository
gets there. The hold is counted by the stuck streak like any other refusal, so a hold that lasts rings
`dispatch_stuck`, and the check-in reads the same message.

"The release the pass would hand its session" is `seldon.release.launch_release`: the pass's own release when it runs
one, since `session_env` names it. A pass that runs no release hands none, so the session's own `seldon` resolves as
any starting process does: the nearest repository's link, else `current` (R33). With no release at all it runs the live
checkout, read at its HEAD.

**Why the pass is not moved (R26).** A re-pin would hand the session a release different from the one its pass, its
supervisor and its hooks run. The session's `seldon` calls would then be one commit and the Stop gate's `seldon` lines
(`hook_argv`, the pass's release) another. That is the mixed-code state SEL-114 was built to end. The hold costs at
most one pass interval in the common case. After seldon merges a change, seldon's own next pass promotes it (R27), and
every repository without a link starts its next fire on `current`. A pinned repository waits for its trial (R34) or the
operator's `release promote <sha> --repository <name>`, and the hold's message names both. A pinned repository's link
is never moved for a task. Its trial is the gate that keeps an untested release off its main (R34), and a task's
dependency is not a reason to skip that gate. R35's move is for a pass that cannot read its own configuration. There
no pass can run at all, and the case is different.

**Rejected, with the reason:**

- **(a) The session checks `RELEASE.json` itself** (FAC-370 ADDENDUM 01's form). It works only when the author knows
  to write the check. That is exactly what AP-13's author did not know. It also spends a launch, and the session's
  tokens, to learn that the launch could not do the work.
- **(b) as a re-pin of the session.** This is the mixed-code state described above.
- **A minimum release by date or version number.** Seldon releases are commits, not versions. "Contains this commit" is
  the exact question; a date is a proxy that a rebase or a held candidate makes false.
- **A registration refusal of a ref the release lacks.** Registration is the wrong time. The task is usually filed
  before the change merges, and the hold has to clear by itself once the release moves.

## 3. Prior art

### Internal (first)

- AD-037-R26 (ADDENDUM 11): a process moves to a new release only by ending. Read and kept: this ruling decides
  which pass may launch the task, never which release a pass runs.
- AD-037-R33, R34, R35 (ADDENDUM 14, SEL-161): a pinned repository's own link, its trial at stated times, and the
  one case (configuration unreadable) where a link follows `current` without a trial. Read; the hold's message points
  at R34 and the by-hand command, and departs from R35 on purpose (section 2).
- AD-038-R8 (c17, SEL-008): a task waiting on another project's task is not ready until that task reaches terminal
  success, and a wait that cannot be read is not ready either. Adopted as the shape: a declared dependency, evaluated
  each pass, and a hold that fails closed. A task id is resolved by its recorded merge, not its graph state, because
  "completed" is not "in a release".
- **factory FAC-370 ADDENDUM 01**: the session-side check. Its place is in section 2 and in the RESULT's return.

### Standard practice (named, not fetched: the task's Network line is `none`)

- **Scheduler placement on a stated requirement**: Kubernetes `nodeSelector` and node affinity. A pod whose requirement
  no node meets stays `Pending` with a recorded reason, and it is never placed on a node that lacks the requirement.
  GitHub Actions `runs-on` labels work the same way: a job waits for a runner carrying the labels. Adopted as the
  whole shape: the task states its requirement, the scheduler (the pass) places it only where the requirement is met,
  and it waits otherwise.
- **Python's `Requires-Python`**: pip refuses a distribution whose requirement the running interpreter does not meet,
  rather than installing it and failing at run time. Adopted: refuse before the launch, not after the work.
- **Version-control ancestry as "contains this change"**: `git merge-base --is-ancestor` (and `git branch --contains`)
  is the standard test of whether a commit's change is in a build. It is used here as is.

## 4. Ruling

- **AD-037-R37. A task may name the seldon changes it depends on in its header block as `**Needs seldon:**`, each a seldon commit or a seldon task id resolved to the merge commit seldon's dispatcher recorded for it; at every evaluation such a task is held on criterion c20 (`release_lacks_change`, with the ref, the release and why) unless the release its pass would hand its session contains every one, and a header or ref that does not resolve holds it too; no pass changes its own or its session's release for a task, and a task without the header is evaluated as before.**
  "The release its pass would hand its session" is the pass's own release, or, for a pass that runs none, what the
  session's `seldon` resolves to (R33), or the live checkout at its HEAD. Containment is commit ancestry in seldon's
  checkout. When `current` holds the change and the session's release does not, the message says how this repository
  reaches it: its next pass when it has no link, or its trial (R34) or `release promote --repository` when it has one.
  The criterion adds a hold and removes none, and the hold counts toward `dispatch_stuck` like any refusal.

## 5. The switch-over

No operator step. A task file that does not carry the header is evaluated exactly as before; the criterion is absent
from its row. Factory and every consumer start writing the header in new tasks (the RESULT's `## For factory` gives
the line). A task already registered cannot gain the header: headers are read from the base file only (AD-038-R11).
It is re-filed as `<id>R` if it needs one, or keeps its session-side check.

## 6. Not in this addendum

1. Registration does not refuse a malformed `**Needs seldon:**` line. The pass holds it with the grammar in its
   message, so it is never launched silently. Adding it to `dispatch.static_checks`, the one function registration and
   the pass share (AD-038-R12), is the next step, and it touches every repository's registration.
2. A seldon change merged by hand, with no `dispatch_finished`, resolves only by its commit.
