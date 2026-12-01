# SEL-084: a third task is refused for a governing note with no prior-art verdict, so that note gets its verdict, and the cause, filed as 1e0c0dea, is found and fixed

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** the factory coordinator (Desktop thread FCT-11; F-044, DN-003). A report from a project in use (F-030 item 4); factory F-052: the cause of a recurring problem is fixed first.
**What is known before this starts (read by the coordinator; nothing re-run).**
- `.seldon/dispatch_stuck.json` at 10:37Z: `b0ce4240` (`cc_tasks/2026-12-01_sel_082_a_filing_a_return_closes_records_that_return_and_the_readme_test_reads_the_lazy_groups_command_list.md`, filed by REVIEW-006) is refused `governing_unverified`. Its Governing line names `docs/design/AD-036_ADDENDUM_19_one_return_answers_every_filing_its_task_answers.md`.
- This is the third time in three days. critical-thinking-ai REVIEW-001-F1R was refused the same way and CTAI-040 produced the verdict; SEL-081 (`7ddfd29e`) was refused over AD-034 ADDENDUM 19 and SEL-082 (`24d364d3`, the coordinator's) produced that verdict this morning. Each time a person or a Desktop thread had to notice the refusal and file the work.
- Factory filed the cause on 2026-11-30: `1e0c0dea`, `cc_tasks/2026-11-30_filing_from_factory_a_task_refused_for_a_missing_prior_art_verdict_stays_refused_and_nothing_does_the_work.md`. It is open and no task answers it.
- A pattern in the three: the governing addendum was written by a dispatched session under `Network: none` and merged without a passing verdict, and the task it governs was filed later by a review session that could not have known.
**Governing:** AD-036 (R1: a note carries External and Internal prior art with receipts; R4: a note governs a task only with a passing verdict for its current bytes). A fix that needs a decision none holds gets an addendum with its prior art and a register record, and that addendum gets its own verdict before this task ends.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.0M tokens. Basis: SEL-082's verdict work was estimated at 0.55M; Part B adds a diagnosis over the event stores, one change with tests, and a return. Reference class (factory `scripts/estimate.py --from-state`, 2026-12-01): build with a design note, template 700k.
**Parts:** A 0.4, B 0.6.
**Network:** none
**Exclusive:** yes (registration and the commit gate)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: the cause filing is on main | check: test -f cc_tasks/2026-11-30_filing_from_factory_a_task_refused_for_a_missing_prior_art_verdict_stays_refused_and_nothing_does_the_work.md

Glob and read every sibling `*third_task_is_refused_for_a_governing_note*ADDENDUM*.md`. Read the filing `1e0c0dea` in full, and SEL-082's and CTAI-040's RESULTs.

## Part A: the note gets its verdict

1. Run `seldon prior-art verify` on AD-036 ADDENDUM 19 and write its first output to `docs/evidence/sel084/verify_before.txt`.
2. Do for it what SEL-082 did for AD-034 ADDENDUM 19: the internal and library arms, one query at a time, receipts kept; External and Internal subsections written from held work; anything cited from memory marked "from recall, not held; not relied on" and listed for a later fetch; nothing else in the addendum changed. Verify until it passes; write the output to `docs/evidence/sel084/verify.txt`; commit the addendum with the verdict ledger in one commit.
3. Say in the RESULT's first line whether `b0ce4240` can now launch.

Acceptance:
- `check: sh -c "grep -q PASS docs/evidence/sel084/verify.txt"` passes.

## Part B: the cause

1. **Count it.** From every registered repository's event store: each `governing_unverified` refusal, the note it named, who wrote that note and under what Network line, whether the note had ever passed a verdict, how long the task stayed refused, and what ended it. List every design note and addendum on main in each repository that has no passing verdict for its current bytes and so will refuse the next task that cites it. Write `docs/evidence/sel084/unverified_notes.md`.
2. **Find where it could have been caught.** For each of the three cases: at which step a verdict could first have been produced (when the addendum was written; when it was committed; when the task that cites it was registered; at the first refusal), and why it was not. Say it in plain words in the RESULT's first lines. Do not stop at "the session had no network": say why a note that cannot be verified by its author merges as governing at all, and whether the internal and library arms (which need no network) would have been enough.
3. **Fix the cause the evidence shows**, the smallest change that makes the refusal stop recurring, with a test that fails first. Whatever the change is, it must not be a new refusal earlier in the line that leaves the work undone (factory F-054 item 1: something missing is work), and it must not waive the verdict. If the evidence shows two causes, fix the one that accounts for more of the count and file the other.
4. For the notes step 1 found unverified today, produce the verdicts here if they are few (five or fewer); otherwise file one task that does, sized from the count.
5. File the return to factory (`seldon cc return`), answering `1e0c0dea`, with `## For the consumer`: what a project must now do, if anything, when its task is refused this way.

Acceptance:
- `check: test -f docs/evidence/sel084/unverified_notes.md` passes.
- `check: sh -c "grep -q '1e0c0dea' cc_tasks/*third_task_is_refused_for_a_governing_note*_RESULT.md"` passes.

## What not to do

- Do not edit a refused task's file or remove a note from a Governing line.
- No external web search and no citation from memory.
- No FUTURE item, and no SPEC-001 or secrets-standard work (F-030 item 4).
