# SEL-088: the tasks held on a recorded FAIL, who ended each hold, and the PASS a FAIL overturned on the same bytes

**Date:** 2026-12-01. **Read from:** SEL-084's census (`docs/evidence/sel084/unverified_notes.md`, rows #3 to #14), the
verdict ledgers of the nine registered repositories (`scripts/sel088/flips.py`, output `flips.json` here), and each
repository's `.seldon/dispatch_last_pass.json` at 2026-12-01 ~20:00Z. Read only.

## 1. The holds that ended only when someone filed the work

Under AD-036-R37 (SEL-084) a note with NO verdict gets one at registration, so a hold that remains is a hold on a
recorded FAIL. SEL-084's census has seven refusals that would still be held that way today: the note failed when it
was verified, or it carried a FAIL recorded earlier.

| census # | repository | task held | note | the FAIL | held for | what ended it |
|---|---|---|---|---|---|---|
| 3 | hazbrief-mcp | HB-130R `69440348` | DN-019 | 11-08 17:48, overturning the 11-06 PASS on the same base bytes (section 2) | 3 h 34 m | a re-verify at 22:11 by whoever noticed |
| 4 | hazbrief-mcp | HB-134R2 `e04e3e92` | DN-019 | as #3 | 4 h 25 m | as #3 |
| 6 | squiddy | SQ-146 `89aa7486` | DN-058 | recorded 11-07 14:02, the day it was drafted | 4 h 50 m | a verify at 18:05 passed the same bytes |
| 7 | factory | FAC-81 `6429918d` | DN-008 | first recorded verdict, 11-29 02:44 | 3 h 24 m | DN-008 edited by hand and verified at 03:45 |
| 8 | critical-thinking-ai | REVIEW-001-F1R `52db96cd` | DN-001 ADDENDUM 07 | no prior-art section at all | 6 h 17 m | CTAI-040, filed by a person |
| 10 | critical-thinking-ai | REVIEW-002-F1R `e656ec3e` | DN-001 ADDENDUM 07 | as #8 | 6 h 22 m | CTAI-040 |
| 11 | seldon | SEL-081 `7ddfd29e` | AD-034 ADDENDUM 19 | its receipts no longer resolved | 2 h 52 m | SEL-082, filed by the factory coordinator (a Desktop thread) |

Every one ended when a person, a Desktop thread or a coordinator noticed the hold and did, or filed, the work. In
four of the seven (#7, #8, #10, #11) the work was an agent's: write or refresh the prior-art section with receipts
(the DN-008 edit, CTAI-040, SEL-082). In three (#3, #4, #6) it was a re-run that passed on the same bytes. Nothing in the line
started either kind. The holds lasted 2 h 52 m to 6 h 22 m, almost 32 hours in all.

At 2026-12-01 ~20:00Z no task is held on c14 in seldon, factory, critical-thinking-ai, hazbrief-mcp, squiddy or
ai-readiness-kg (`dispatch_last_pass.json`). SEL-085 and `b0ce4240` ended with SEL-084's merge.

### Who should produce the verdict work, and when (Part A step 2)

- **The dispatcher, on the pass that sees the hold.** The dispatcher already turns held states into work without a
  person: the OODA knowledge source runs a review on a pass (AD-038-R16, R17), an answering task files its own return
  at merge (AD-036-R16), and a held coordination-lane task is the coordinator's, not the operator's (AD-038-R52). c14
  is evaluated on every pass, so the pass is the first point that knows a task is held and on which note.
- **Through `seldon cc file`'s own call** (`filing.file_task`, AD-038-R20): the task is written, committed and
  registered under the filing lock, so it goes through every gate a person's filing does. The shape is SEL-082's,
  which CTAI-040 and SEL-084 Part A also followed.
- **Bounded.** One open verdict task per note; at most `dispatch.verdict_work.max_filings_per_note` (2) filings per
  note; then one escalation to a person per note bytes. factory's FAC-126 reading (`../factory/docs/after_action/
  2026-11-30_what_is_published_on_agents_acting_asking_and_being_stopped.md`): a gap the agent can close is the agent's
  work (Anthropic, "Trustworthy agents in practice"; Feng et al. p. 7), a passage that says "produce it" without a
  bound has no published support for the unbounded case, and "exceeding failure thresholds" is a published trigger for
  escalating to a person (OpenAI, "A practical guide to building agents", p. 31).
- **Not chosen: the dispatcher re-running `prior-art verify` on a recorded FAIL.** It would have ended #3, #4 and #6
  sooner. But R37 rules that registration never re-runs a recorded verdict ("a recorded FAIL is work for an agent, not
  for a re-run"), and a FAIL the machine re-runs every pass until the environment lets it pass is a verdict waived by
  repetition. The filed task's first step is that re-run, done by an agent who
  records it and reads why it now passes. That kept #6's and DN-019's pass, at the price of a session.
- **Not chosen: a check earlier in the line** (refuse the note's commit, refuse the task's registration). F-054 and
  this task's own constraint rule out a new refusal, and AD-036 ADDENDUM 05 moved this refusal out of the commit for
  the reason it would return: a refused commit dirties the tree and stalls the queue.

## 2. Part B: the PASS a FAIL overturned on the same bytes

`flips.json` lists every (note, sha256) in the nine ledgers whose verdicts run PASS then FAIL. There are four, out of
48 keys verified more than once across 373 verdicts.

| repository | note | PASS | FAIL | ended by a PASS | same addenda | the FAIL's failing receipts |
|---|---|---|---|---|---|---|
| seldon | AD-036 (base) | 10-10 02:11 | 10-20 02:42 | 10-20 14:51 | no | `release_unavailable` (a release the index no longer served), `id_not_returned` |
| hazbrief-mcp | DN-019 `5daea972` | 11-05 01:44 | 11-06 02:04 | no (the note was edited) | yes | `release_unavailable` (the kit's `index:` block had changed) |
| hazbrief-mcp | DN-019 `e26b3963` | 11-06 02:06 | 11-08 17:48 | 11-08 22:11 | no | `release_unavailable` (no register commit carried the release) |
| ai-readiness-kg | DN-016 `0758b053` | 10-15 17:57 | 10-15 18:00 | no (the note was edited 38 s later) | yes | `id_not_returned` (a cited file's bytes changed) |

**What made DN-019's same bytes fail on 2026-11-08 17:48.** Not the note and not the tool (both verdicts are
`prior-art/1`). The base note's line-62 library receipt names release `library_graph_20261105_sq114_a`, sha256
`7b72aaa89fe005d3`. squiddy's index stage served that release before its seal registered it (SQ-114 halted at
`conformance`, SQ-114R at `index-parity`; "No line was appended to `EXPORT_VERSIONS.md`"). DN-019 was verified PASS on
11-06 while the served index still carried it. Once `20261106_sq125_c` was sealed and served, verify had to rebuild
`7b72...` from the register, and no register commit carried it: `release_unavailable`. AD-036 ADDENDUM 11 (SEL-029,
merged 2026-11-08 18:40Z, 52 minutes after the FAIL) records this case as its evidence item 1. Since then a receipt
whose release cannot be rebuilt is checked against a release the library does carry (`pass (superseded)`), which is
what the 22:11 verify recorded. The FAIL also verified a different set: it carried ADDENDUM 01, which the PASS had
not, because the ledger key is the base note's sha256 alone and a later addendum joins its base's verdict.

**Is newest-wins the right rule for a re-run that changes nothing in the note? Kept.** A verdict is the result of
re-running receipts against the evidence they name: releases, commits and the bytes of cited files. All four flips
were that evidence changing or becoming unreadable, never the note and never the tool. A receipt that can no longer be
re-run is a claim that can no longer be checked. Letting the older PASS stand would let a note govern on evidence
nobody can now reach. It would also apply only to notes someone happened to re-verify, and it would not have helped
the one case that held tasks, because that FAIL verified a different set (the addendum had joined). What the census
holds against newest-wins is the time, 3 h 34 m and 4 h 25 m, and that was the time nobody started the work. Part A
now files that work on the pass that sees the hold, and its first step is the re-verify that passed at 22:11. The
cause class (a release served but never registered) was fixed at the tool by AD-036 ADDENDUM 11; no flip is in any
ledger after 2026-11-08. The test `test_sel088_newest_verdict_wins_on_the_same_bytes_kept_with_its_reason` pins the
rule.
