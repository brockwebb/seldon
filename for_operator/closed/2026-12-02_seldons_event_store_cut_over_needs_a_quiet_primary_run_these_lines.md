Closed by the factory, 2026-12-03T04:53:41Z: run by scripts/quiet_window.py (FAC-198) without him; output in docs/evidence/sel103/cut_over_output.txt.
---
title: Seldon's event store cut-over (SEL-103 Part B) has to run in a quiet primary; here are the lines
ask: After SEL-103 merges, run the six lines below in a shell in the seldon primary checkout, then on or after 2026-12-09 run the two Part C lines.
recommendation: Run it. The command refuses anything unsafe on its own (a held lease, a session in flight, a dirty tree, another branch, unreconciled kept-tree lines), so a refusal costs nothing; it is reversible by `seldon events cut-over --back`.
links: [cc_tasks/2026-12-02_SEL-103_seldons_event_store_cuts_over_to_the_common_directory_and_its_ref_RESULT.md, docs/design/AD-040_ADDENDUM_02_the_cut_over_command_what_it_refuses_and_what_a_kept_branch_meets_after_it.md]
---

**Why this is on your desk.** SEL-103 Part B is "run `seldon events cut-over` in the primary under the pass lease,
with no session in flight". A dispatched session cannot do it: while it runs, it is itself the session in flight and
the dispatcher holds the pass lease for it, and Claude Code refuses its git in the primary checkout. The command
needs SEL-103's code on main, so it runs after the merge. Nothing here needs a judgment; it is a recipe.

**Part B: where:** a terminal (zsh), not Claude Code. **Order:** 1 to 6, one after the other.

```
cd ~/GitHub/seldon && git pull --ff-only && touch .seldon/DISPATCH_STOP
seldon dispatch status
seldon events cut-over --dry-run
seldon events cut-over 2>&1 | tee /tmp/sel103_cut_over.txt
seldon verify 2>&1 | grep -A3 "Event log"
rm .seldon/DISPATCH_STOP
```

Line 2: go on only when it shows no task in flight and no held lease (if one is, wait and re-run line 2). Line 4
refuses, naming why, if anything is not quiet; fix what it names and re-run it. Line 5 should say the Event log check
passed (the ref is on origin). To keep the record (optional; any later session can do it from the file):
`mkdir -p docs/evidence/sel103 && cp /tmp/sel103_cut_over.txt docs/evidence/sel103/cut_over_output.txt && git add docs/evidence/sel103/cut_over_output.txt && git commit -m "evidence: SEL-103 Part B cut-over output" && git push`

Kept worktrees (Part B step 2): read on 2026-12-02, none of the 21 holds a store line main lacks
(`docs/evidence/sel103/kept_trees.txt`), so no `reconcile-kept` is needed; the cut-over re-reads this and refuses if it
changed. Eight kept branches changed the store file; if one is ever re-gated or redriven, its rebase stops on a
modify/delete of `seldon_events.jsonl` (Issue eff501be).

**Part C: on or after 2026-12-09 (seven days after line 4), same terminal:**

```
cd ~/GitHub/seldon && python docs/evidence/sel091/data.py > /tmp/sel103_week.txt
seldon events replay-check --project-dir . 2>&1 | tee -a /tmp/sel103_week.txt
```

Compare seldon's "store-related blocks" in `/tmp/sel103_week.txt` with the 8 before the cut-over
(`docs/evidence/sel103/data_before_cut_over.txt`): any new row dated after the cut-over, a "seal compare-and-swap"
refusal, retries on more than one a day, or a replay-check disagreement is AD-040 section 8's "wrong" reading, and the
reversal is `seldon events cut-over --back` (same quiet-primary lines 1, 2, 4, 6). If none, the consumers' cut-over
goes to factory's filing `cc_tasks/2026-12-01_filing_from_seldon_the_event_store_cut_over_in_every_repository_after_sel096.md`.
