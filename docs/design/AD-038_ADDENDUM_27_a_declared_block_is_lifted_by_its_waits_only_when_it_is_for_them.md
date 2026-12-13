# AD-038 ADDENDUM 27: a declared block is lifted by its satisfied waits only when it is for them

**Date:** 2026-12-13. **Status:** Accepted. Implemented by SEL-235
(`cc_tasks/2026-12-13_SEL-235_filing_ad57d4de_is_answered_a_declared_block_is_lifted_by_its_satisfie.md`, task
`ee4dcbb7`), authored by factory OODA-386 (its change 2). The operator may override it afterwards.
**Answers:** seldon filing `ad57d4de`
(`cc_tasks/2026-12-09_filing_from_factory_a_declared_hold_is_lifted_when_the_tasks_other_waits_are_satisfied.md`),
filed by factory OODA-347.
**Amends:** AD-038-R9's lift case (AD-038 ADDENDUM 02, section 2). **New:** AD-038-R55.
**Code:** `seldon/core/redrive.py` (`WAIT_BLOCK_OPENING`, `TASK_NUMBER`, `TASK_ID`, `EVENT_HOLD_KEPT`,
`block_for_waits`, `_waited_names`, `_record_hold_kept`, `lift_satisfied_waits`); the `seldon task wait-on` help
text in `seldon/commands/task.py`.
**Tests:** `tests/test_a_declared_hold_is_not_lifted_by_its_waits.py` (21). SEL-008's 38 stay green. Red first on
main's code: `docs/evidence/declared_hold_lift/red.txt`.

## 1. Evidence

`docs/evidence/declared_hold_lift/before.md` reads all 22 event stores. Four `dispatch_redrive`s with `stop_reason:
waits_on_satisfied` were recorded, from 2026-12-06 to 2026-12-08, two in factory and two in seldon. They are exactly
the filing's four rows. Every one lifted a block a Desktop thread had declared. No stored reason opened "waits on", and
none named only its waits. Three were holds placed on the operator's or the coordinator's word, and two of those said in
their own text that only a hand releases them ("Unblock by hand", "Release with state=accepted"). The fourth,
FAC-326's, held the task until SEL-170 landed. Its only wait at the time was SEL-158, which had completed. The cause is
in `lift_satisfied_waits`: it selected every blocked task with waits and no `dispatcher:` claim, and it redrove the task
when the waits were met without reading `block_reason`. AD-038-R9 says it should do exactly that. The rule, not the
code, made no distinction between a hold and a wait.

On 2026-12-13 no live blocked task with cross-project waits exists in seldon, factory, squiddy, critical-thinking-ai,
hazbrief-mcp or ai-readiness-kg. This ruling changes no state at the moment it lands.

## 2. Prior art

### Internal

- AD-038-R7 already gives every block a stored reason, and the dispatcher's own blocks already carry a machine-read
  opening (`dispatcher: `, `seldon.core.dispatch.BLOCK_REASON_PREFIX`). The held ring's remedy (SEL-074) and its
  escalation (AD-038 ADDENDUM 23) read past that opening, and the escalation already treats a declared hold as
  something "placed on purpose and lifted by whoever placed it". This ruling gives the declared side the same kind of
  marker: "waits on" says the block is for the waits.
- factory F-026 (his holds are not lifted by the machine) is the rule the four lifts broke.
- saved receipt: 243b5bcc5e306ac3
- saved receipt: bd6784b20de87901

### External

Cited from the task's header and from memory. This task's Network line is `none`.

- saved receipt: c2fe659805044ae0

  The graph arm's rows are agent-planning and LLM papers, found by the query's words. Their ids show nothing on
  scheduler holds, and they were not read one by one. The sources below decided the form.

- **Kubernetes Job `spec.suspend`** (kubernetes.io, "Jobs", section "Suspending a Job"): a flag that only whoever set
  it clears. It is separate from the readiness of anything the job waits on. *Decided here:* a hold is a different
  thing from a wait, and only a hand lifts it.
- **Argo Workflows `suspend` template**: it resumes on `argo resume` or on its own stated duration, never when a
  dependency finishes. *Decided here:* the same. The one release the machine makes is for a block that says it is
  the waits.
- **Jira**: "is blocked by" is a link, a dependency. "On Hold" is a status that no transition of a link leaves.
  *Decided here:* the dependency is `waits_on_external` (AD-038-R8). The hold is a block whose reason is anything
  other than those waits.

R9 read every declared block as a dependency wait. This ruling departs from R9 and follows the three sources above.

## 3. The rule, and the filing's two questions

**(1) Should a declared block be lifted only when its stored reason is the waits themselves?** Yes. A declared block is
lifted by its satisfied waits only when its reason was written for them. That means the reason opens with the words
"waits on" and every task it names is one of the task's recorded waits. Every other declared block is a hold, and the
waits being met does not lift it. The task's recommendation also named `wait-on` itself as a writer. It is not one:
`wait-on` writes a wait and no block (`cross_project.add_wait`), so the only blocks are those written with a reason.

**(2) What is the sanctioned way to hold a task whose external waits are satisfied?** Block it with a reason in any
words other than "waits on <the waited tasks>": `seldon task update <id> --state blocked --reason "held by ... on the
operator's word: ..."`. The hold stays until `seldon task update <id> --state accepted` or `seldon dispatch redrive
<id>` lifts it. To hold a task until a task in another graph lands, record that task as a wait
(`seldon task wait-on <id> <project>:<prefix>`). Then the block "waits on <it>" is lifted when it lands. This is what
OODA-347 did for FAC-326.

**How a reason is read.** A reason is prose. Since R7 it has been the only record of why a block was set, and no block
carries a separate machine-readable origin. So the reading fails closed: anything it cannot tell is a wait counts as a
hold. A hold costs a hand and is kept in view by the held ring (AD-038-R36). A wrong lift costs a launch nobody meant
(FAC-326 sat launchable for thirteen hours). A task is named by its number, as task files spell it (`SEL-158`,
`SQ-048R`), or by an artifact id or prefix of at least eight hex digits, bare or as `<project>:<prefix>`. A waited
task's number is the first one in its name (the task-file stem) and the first one in its description. Only the leading
number counts, because a description may mention the task that replaces it. Anything else that reads as a task number,
such as a decision label like `AD-038`, keeps the hold. A "waits on" that names no task keeps it too, and so does a
block with no reason at all (one written before R7).

**The four recorded rows under this rule.** All four are holds and would have stayed. Three do not open with "waits
on". FAC-326's names SEL-170, which was not a wait at the time, and does not open with "waits on" either.

**The kept hold is recorded.** When every wait of a declared hold is met, the pass writes one `dispatch_hold_kept`
event. Its fields are the task, the block event it answers, the reason, the waits, why the hold stays and the command
that clears it. It is written once per block, not on every pass (DN-006 decision 7). A hold lifted and placed again
is a new block and gets a new record. From then on the held ring keeps the hold in view.

## 4. Rulings

- **AD-038-R55. A declared block on a task with cross-project waits is lifted by AD-038-R9 only when its stored reason was written for those waits: it opens with "waits on" (or "wait on", in any case) and names at least one task, and every task it names, by task number or by artifact id or prefix, is one of the task's recorded waits; any other declared block, a reasonless one included, is a hold that only `seldon task update` or `seldon dispatch redrive` lifts, and the lift pass records each such hold whose waits are all satisfied once, as `dispatch_hold_kept`.**
  This amends R9's lift case and changes nothing else in R9. c17's hold on unsatisfied or unreadable waits stays as it
  was. A dispatcher-claimed block keeps AD-038-R2's rule and gets no `dispatch_hold_kept`. A waited task's number is
  read from the first task number in its name and the first in its description. A reason the reading cannot place
  counts as a hold.

## 5. What is not changed

The dispatcher's own redrives (AD-038-R2, R53, AD-034-R21) are unchanged, and so are c17, the held ring and its
owner, and `seldon verify`'s "Blocks and waits". `seldon task update --reason` and the MCP `seldon_task_update` write
reasons as before. No surface rewrites an existing reason.
