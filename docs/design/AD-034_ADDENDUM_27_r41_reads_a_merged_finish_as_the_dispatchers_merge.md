# AD-034 ADDENDUM 27: R41 reads a merged finish as the dispatcher's merge

**Date:** 2026-12-03. **Status:** Accepted. Decided by SEL-125
(`cc_tasks/2026-12-03_SEL-125_r41_reads_a_merged_finish_as_the_dispatchers_merge_and_the_five_return_unfiled_tasks_are_completed.md`),
authored by factory OODA-233 from SEL-117's RESULT (step 4 and its "Observation (not built)" section).
**Amends:** AD-034-R41 (the completion guard on a held task's move into `completed`). **Reads, does not amend:**
AD-034-R26 (a merge is made on recorded gate evidence), AD-034-R39 (what counts as a merge on a passing full gate),
AD-034 ADDENDUM 25 (a merged task completes only on Parts its merged launch recorded), SEL-083's `held_remedy` for
`return_unfiled`.
**Code:** `seldon/core/completion_gate.py` (`newest_finish`, `commit_on_branch`, `merged_finish`,
`MERGED_FINISH_OUTCOMES`, `blocked_completion`); `seldon/core/gate_plan.py` (`full_pass_evidence`, split out of
`_merged_on_full_pass` so R39 and R41 read one definition).
**Tests:** `tests/test_sel125_r41_reads_a_merged_finish.py`.

## 1. Why

SEL-106 (`b39a338d`) merged (commit `c7edbecd`) on a passing full merge gate (`gate_run` `c01bbfc0`, tier full, clean)
and was blocked at the same finish `return_unfiled (merged)`, because its RESULT had no `## For factory` section.
SEL-117 added the section and filed the return, then ran `seldon cc complete` as SEL-083's `held_remedy` says. R41
refused it: "this task is blocked, so the dispatcher did not merge it, and no passing full gate is recorded for the
tree `main` holds now". `r41_held` holds any task blocked after its newest launch, and `blocked_completion` read only a
full gate of main's current tree, never the merge the task's own `dispatch_finished` records. Every task blocked
`return_unfiled (merged)` therefore waited for a scheduled full gate of main to pass, or for the operator's
`--ungated`, which a session does not take. The refusal's words were also false of such a task.

## 2. Prior art

- **Guard conditions on state-machine transitions** (OMG SysML v2 and KerML; UML statecharts), which this module's
  docstring already cites: the guard stays on the transition into `completed`. This addendum changes what evidence
  the guard reads, not where it sits.
- **Recovery reads the commit record** (Gray and Reuter, *Transaction Processing: Concepts and Techniques*, 1993,
  ch. 9 and 10, write-ahead logging and restart): once a commit record is durably in the log, the transaction is
  committed, and recovery redoes from that record rather than re-running the work or asking for fresh proof. The
  merge round's `dispatch_finished` is that record: it names the commit main moved to and the R26 evidence it moved
  on. Asking a new full gate of main for work that record already shows committed is re-running the transaction.
- **The definition R39 already reads** of "a merged finish on a passing full gate of the tip" (`gate_plan._merged_on_full_pass`,
  SEL-055, narrowed by SEL-062 F-19 for scoped pass records). R41 adopts it unchanged, now as
  `gate_plan.full_pass_evidence`, instead of writing a second definition.

## 3. Ruling

AD-034-R41 is amended (record `seldon:AD-034-R41`, an amend event). <a id="AD-034-R41-SEL-125"></a>Amendment 27.1:
a held task passes R41 on the merge its own finish records when the task's newest `dispatch_finished` after its newest
`dispatch_launched` has outcome `merged` or `return_unfiled`, records `merge.commit`, carries `merge.gate_evidence`
that is a passing full gate of the tip by `gate_plan.full_pass_evidence` (a full `merge_gate` or `regate` that read
ok, a full `gate_run`, or a declared pass record not scoped by `tree_paths`), any `gate_run` that evidence names is in
the store as a passing, clean, full gate, and `git merge-base --is-ancestor <commit> <dispatch branch>` holds in the
primary checkout. The completion records `completion_evidence`, `completion_gate`, `completion_gate_kind` (as a
`by: merge` completion does) and `completion_merge` (the commit). A finish whose merge does not meet this is refused
`blocked_ungated` naming the merge and why it does not count, never "the dispatcher did not merge it"; a held task
whose finish records no merge is refused as before.

What it reads, part by part:

1. **The finish.** Only the newest finish after the newest launch: a redrive is read by its own launch's finish, and
   a redrive with no finish yet has none (F-04's rule, kept).
2. **The outcome.** `merged` and `return_unfiled` only. The round reads Parts before the return (ADDENDUM 25), so a
   `return_unfiled` finish carried every declared Part and owed only its return. A `parts_not_in_merge` merge lacks a
   Part; its remedy stays a redrive.
3. **The evidence.** A full gate only, as R41 has asked since REVIEW-001 F-03. A Stop gate's checks (`stop_gate`), a
   kept branch's regate of its declared checks (`kept_regate`), a scoped gate or a pass record scoped by `tree_paths`
   are R26 evidence for the merge, but not a full gate of the tip, so R41 still asks a full gate of main for them.
4. **The commit.** It must be on the dispatch branch: a merge record whose commit main no longer holds (a rewritten
   branch) is not evidence of what main holds. When it is, the task's dispatch branch is not also tested by
   `git cherry` (ADDENDUM 15): the merge commit is the branch's work as it landed.

## 4. What it does not do

- It does not change the operator's `--ungated`, the `by: merge` completion, `returns.py`, `stations.py` or
  `dispatch.py`. Whether the return is filed is AD-036-R16's question, asked where it always was.
- It admits none of SEL-112, SEL-113, SEL-115 or SEL-116, nor squiddy SQ-180: their finishes record merges on
  `stop_gate` evidence (seldon) and on a pass record scoped by `tree_paths` (squiddy), which are not full gates. They
  complete once a full gate of main passes, or by the operator's override. SEL-125's RESULT records each refusal.
