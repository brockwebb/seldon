`b0ce4240` can launch once this branch is on main. AD-036 ADDENDUM 19 passes `seldon prior-art verify`, and its verdict is ledger event `c759f1da`. It passed before anything in it was changed, too (`docs/evidence/sel084/verify_before.txt`, PASS on its old bytes `f0a8110101f7`). Nobody had ever run the recorded verify.

Where it could have been caught, in plain words. In all three named cases the note was an addendum. The commit gate exempts addenda: an addendum is meant to be verified as part of its base note. But AD-034 and AD-036 are baseline notes, and nothing ever verifies them. And c14 judges an addendum named by path as itself. So the addendum was committed and merged with no verdict, and nothing recorded one:

- **Commit:** exempt.
- **Merge:** the merge has no prior-art step.
- **Registration of the citing task:** it verified only notes git did not hold, and it reads an addendum path as its base note.
- **First refusal:** the dispatcher prints a command and waits for a person.

The author's `Network: none` was not the cause. The internal and library arms need no network, and they were enough. Both seldon addenda passed unchanged as soon as a verify was recorded: AD-036 ADDENDUM 19, and AD-034 ADDENDUM 20, which is holding SEL-085 right now. AD-034 ADDENDUM 19 needed its stale receipts refreshed. That is also network-free work (SEL-082). critical-thinking-ai's DN-001 ADDENDUM 07 needed both subsections written, again network-free (CTAI-040).

A note that cannot be verified by its author merges as governing because nothing between the author and the citing task asks for a verdict. The fix puts the verdict where a note first governs anything: AD-036-R37 makes registration produce it.

# RESULT: SEL-084, the cause filed as factory 1e0c0dea is found and fixed

Recall used: none. I read the eight hits. SEL-082's RESULT set Part A's shape, but the task file had already named that shape. None of the hits changed the approach.

**Spend:** 296,708 tokens at Part B's `part_complete` (estimate 1.0M); Part A closed at 136,504. Wall time 3,794 s. No addendum to this task existed. `Network: none`; nothing was fetched.

## Part A: AD-036 ADDENDUM 19 gets its verdict

1. `docs/evidence/sel084/verify_before.txt`: PASS, sha256 `f0a8110101f7`, run with `--no-record`. The addendum's own two receipts and its family's receipts all pass. Its one External item, Hohpe and Woolf, was cited from memory with no receipt of its own; the family's library receipts in other addenda carried the subsection.
2. The searches, one query at a time:
   - **Library arm:** six queries, each over seldon-biblio and the shared library (12 receipts). Nothing held: neither graph holds a messaging or enterprise-integration source.
   - **Internal arm:** eight queries across the 11 registered repositories, with `--note` set to the addendum. Outside AD-036's own family, Hohpe and Woolf are named twice, each for another pattern and each from memory: squiddy DN-041 ADDENDUM 01 and AD-038 ADDENDUM 14. Nothing internal contradicts R36.
   - The External item is now marked "From recall, not held; not relied on". It is listed for a later fetch: Hohpe and Woolf, *Enterprise Integration Patterns* (2003), "Aggregator" and "Correlation Identifier".
   - Section 2 is the only part changed. Every receipt is in `docs/evidence/sel084/receipts_{library,internal}.txt`.
3. `docs/evidence/sel084/verify.txt`: PASS on sha256 `1deb975d4c1e`, with all 40 of the addendum's receipts passing. The verdict is ledger event `c759f1da`.
   - `verify` committed the ledger itself (`776ff60`), before the addendum commit (`17b9e77`), as it did for SEL-082. So the addendum and its verdict are two adjacent commits, not one. The commit gate accepted that order.
   - Checked in this worktree: `dispatch.governing_unverified` on `b0ce4240`'s file returns `[]`.

## Part B: the cause

### 1. Count (`docs/evidence/sel084/unverified_notes.md`)

There were 14 `governing_unverified` refusals in five repositories' event stores, plus SEL-085 from seldon's `.seldon/dispatch_stuck.json`. Each row has the note, its author and Network line, the verdict history, how long the task was refused, and what ended it. By cause:

- **A, 6 refusals:** an addendum reached main with no verdict ever recorded.
- **B, 4 refusals:** a Desktop `draft:` note was never verified afterwards.
- **C, 2 refusals:** a PASS was overturned by a later FAIL on the same bytes.
- **D, 2 refusals:** a path outside the Governing line was read as governing. AD-036-R15 already fixed this.

Nine of the 14 were refused for a MISSING verdict, not a failing one. Refused times ran from 1 h 26 m to 6 h 22 m, and four tasks never launched (two re-filed, two still open).

Today 142 files on the nine mains have no passing verdict for their current bytes, outside their baselines. 140 of them are addenda.

### 2. Where it could have been caught

This is in the first lines above. In detail:

| case | when written | when committed | when the citing task was registered | first refusal |
|---|---|---|---|---|
| AD-036 ADDENDUM 19 (b0ce4240) | SEL-074 under `Network: none`; its receipts would have passed then, as they do now | exempt (`gate.exempt_globs`) | REVIEW-006's registration printed a HOLD; it verified nothing, because the note was tracked | the dispatcher printed the verify command and wrote `dispatch_stuck`; a person filed this task |
| AD-034 ADDENDUM 19 (SEL-081) | SEL-078 under `Network: none`; three items cited from recall | exempt | HOLD only | a person filed SEL-082 |
| DN-001 ADDENDUM 07 (REVIEW-001-F1R, REVIEW-002-F1R) | Desktop, with no prior-art subsections | committed by registration as `draft:`. Registration verified the base DN-001, because `governing_commit.governing_notes` maps an addendum path to its base; c14 does not | HOLD | a person filed CTAI-040 |

The internal and library arms, which need no network, were enough in all three cases.

### 3. The fix (AD-036 ADDENDUM 20, AD-036-R37), test first

`register_task_file` now runs `prior-art verify` on every governing note that c14 would hold for having no verdict at all for its current bytes. It verifies the note as c14 judges it, so an addendum named by path is verified as itself. It records the verdict and commits it:

- with registration's own commit when registration is committing notes;
- otherwise as a path-scoped `record: prior-art verify ...` commit through the hooks, as the CLI does.

A note that passes no longer holds the task. A FAIL is recorded and still holds the task, and the HOLD line now names the verdict's problems instead of "run verify". A recorded verdict is never re-run, so nothing is waived. There is no new refusal: registration refuses nothing it did not refuse before.

The fix lives in registration because that is the first point at which a note governs anything, and every task passes through it. A Desktop task does too, through the reconciler's registration.

It covers 9 of the 14 refusals: A's 6 and B's #7, #9 and #13. Of those nine, three pass unchanged and are never held again. The rest are held on a named FAIL, which is the case SEL-088 takes up.

- **Code:**
  - `seldon/core/governing_commit.py`: `verify_missing`, `verified_line`.
  - `seldon/commands/cc.py`: `register_task_file`.
  - `seldon/mcp_server.py`: the MCP tool prints the new line.
- **Tests:** `tests/test_sel084_registration_records_a_missing_verdict.py`, 5 tests on real git, the real hook and Neo4j.
  - Red on the pre-fix code (`docs/evidence/sel084/red_before_fix.txt`, from a git-archive copy of `17b9e77`): 3 failed, 2 passed. The two that passed are the premise test and the never-re-run test, which hold on both codes.
  - Green after the fix: 5 passed.
  - `tests/test_cc_register_commits_note.py`'s `StubLibrary` gained a no-op `close`, because `verify_note` closes an arm it built.
- **ADDENDUM 20:**
  - **Searches:** 5 library queries over both graphs and 7 internal queries.
  - **Internal grounding:** factory F-054 and DN-010-D1, AD-036 ADDENDUM 05 and 11, AD-032 FC-28.
  - **External:** build systems and jidoka, both marked from recall.
  - **Register record:** `docs/decisions/register/pending/00001_0644c75175c37837_seldon-ad-036-r37_accept.yaml`.
  - **Verdict:** PASS, ledger event `1ed2384a`, sha256 `8fcd0a1166b3` (`docs/evidence/sel084/verify_ad036_addendum_20.txt`).
- **The other cause, filed:**
  - SEL-088 (`31da7781`): a task held on a recorded FAIL gets its prior-art work started without a person. It covers cases #6, #7, #8, #10 and #11 under R37, and C's same-bytes overturn (#3, #4).

### 4. The notes unverified today

There are 142, more than five, so I filed one task: SEL-089 (`e8cf58b5`). It records a verdict for each with a checkpointed, network-free loop (about 3 to 5 h of wall clock, zero model calls) and lists the failures, with per-repository follow-ups if more than five fail.

One more, done here because a task was held on it at this moment: AD-034 ADDENDUM 20 (SEL-085, `0106ea87`) passed unchanged. Its verdict is ledger event `7c3f89b3` (`docs/evidence/sel084/verify_ad034_addendum_20.txt`), so SEL-085's c14 clears when this branch merges.

### 5. The return

Filed with `seldon cc return` answering `seldon:2026-11-30_filing_from_factory_a_task_refused_for_a_missing_prior_art_verdict_stays_refused_and_nothing_does_the_work` (`1e0c0dea`). It carries the section below.

## Full suite

`pytest tests/ -n 6` on this branch at `f4681ef3`, with this worktree's code: **4,294 passed, 8 skipped, 1 failed** in
24 min 38 s. The failure is `tests/test_sel073_part_b.py::test_part_b_every_command_the_readme_names_ships`
(`set(cli.commands)` empty on that worker). That is REVIEW-006 F-08, the load-order defect `b0ce4240` exists to fix.
It touches nothing this task changed. Every `sel084`, `cc_register`, `desk001` and `disp003` test passes.

## The return

Factory FAC-158 (`4ad66cc9`), `factory/cc_tasks/2026-12-01_FAC-158_a_third_task_is_refused_for_a_governing_note_with_no_prior_art_verdict.md`.
It closed seldon's filing `1e0c0dea` (store lines committed as their own commit on this branch).

## For factory

0. Check that seldon's main carries the change before relying on it: `grep -q 'def verify_missing' ../seldon/seldon/core/governing_commit.py`. If that fails, SEL-084 has not merged yet: do step 2 by hand for any held task.
1. Your three questions, answered from seldon's code and SEL-084's census (`seldon/docs/evidence/sel084/unverified_notes.md`):
   - **What seldon intends, and who does it.**
     - A governing note with no verdict at all for its bytes now gets one when the task naming it is registered (AD-036-R37). No person and no session is involved.
     - A note that FAILS is still held, and the HOLD line names its problems. The work is the CTAI-040 / SEL-082 shape: internal and library arms, recalled items marked, verify until it passes. Until SEL-088 (seldon `31da7781`) decides the machine's route, the session or coordinator that sees the hold files that task in the same turn, as FAC-125 already tells factory's check-in.
   - **How many refusal criteria are of this kind.** This is read from `dispatch.first_refusal_reason`, not measured.
     - Known agent or machine work: `governing_unverified` (verify or prior art), `union_attribute_missing` (`seldon hooks install`), `premise_false` (the premise review's Issue), `launch_failed` (redrive), `dirty_tree` (the reconciler commits) and `disk_short` (prune merged worktrees, as FAC-122 did).
     - A person's, by design: `stop_file` and `disabled` (his controls) and `above_band` (a spend gate).
     - Waits on other work: `waits_on_*` and `ooda_pending`. `ooda_blocked` is a question.
     - Fixed at registration since SEL-011: `network_undeclared`, `concurrency_undeclared` and `spend_unreadable`.
   - **Not another check.** R37 adds no refusal. It produces what was missing at the point where the old code only printed a HOLD.
2. **What a project must do now when a task is refused `governing_unverified`:**
   - If the task was registered before R37 merged (its HOLD line says "no prior-art verdict for its current bytes"), run `seldon prior-art verify <note>` once in the note's repository. It records and commits the verdict.
   - If the verdict is FAIL, file the verdict task in the CTAI-040 shape in the note's repository. Do not edit the held task or drop the note from its Governing line.
3. Nothing else is asked of factory.
