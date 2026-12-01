# SEL-092: where the event store lives is decided, from SEL-079's table, the record of fourteen fixes and held prior art, and the change is planned

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** the factory coordinator (Desktop thread FCT-11; F-044, DN-003). A report from projects in use (F-030 item 4): five repositories pay this cost on every merge.
**His words (2026-12-01 11:40 EST), which set how this task works:** "Why am I needed in that process? ... to automatically assume that I have to be involved and provide instructions is the wrong pattern again. That is not level 4+ thinking." "We don't do band-aids. We don't do kludges. We don't do short-term, short-sighted, vibe-coded fixes. We do root cause analysis. We do research on what the literature might already say about it, or are there design patterns that have already solved the particular issue that we're experiencing. Then once we've gathered the data, we make the decisions, thinking critically about the outcomes and implications and impacts to the system, especially with respect to complexity and cost and additional burden. And we make good design choices that way."
The coordinator had told him twice that the store's placement was "a decision you can make". That was wrong: nothing about it needs anything only he holds. This task makes the decision and records it; he overrides afterwards if he disagrees.
**What is known before this starts.**
- SEL-079's RESULT, the tracked-against-untracked table (16 runs a row, under load): union-merge test before AD-034-R43, tracked 6 failed and untracked 0; record commit 9.2 s tracked against 0.3 s untracked. After SEL-079's fix a tracked record commit takes 1.7 s against 0.3 to 0.4 s. Its sentence: the tracked store cost merges by a race on the file (closed by R43) and by time (fixed by SEL-079).
- SEL-079 ADDENDUM 01 section 3: fourteen fixes of this class in eleven weeks (2026-09-16 to AD-034-R43); AD-034-R19, R27 and R43 close the same commit-to-fast-forward window for three different writers; 298 of 661 commits on main since 2026-11-23 are `record:` commits; no record weighs why the store is a tracked file in the working tree (it entered git in `cecc3e1`, 2026-03-15).
- Counter-evidence in the same addendum: seldon's own store holds no merge block from this cause in production; it has cost merges only through tests of the parallel path under gate load. Factory opted into parallel dispatch at two on 2026-12-01, so that is no longer only a test condition.
- SEL-081 gave R43's lock a bounded wait. REVIEW-005 and REVIEW-006 hold the open findings on the lock.
**Governing:** AD-034 (R4: every write to main in the primary happens under the pass lease; R19, R27, R43), AD-038-R1 (the dispatcher reconciles the event store), AD-036 (R1 and R4: the note this task writes carries External and Internal prior art with receipts and passes its verdict before the task ends).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.2M tokens. Basis: SEL-075 (a ruling with an addendum and prior-art receipts) was estimated at 0.8M; this adds fetching and reading four to eight external sources and a migration plan across five repositories. Reference class (factory `scripts/estimate.py --from-state`, 2026-12-01): build with a design note, template 700k; raised because prior-art arms have run long here.
**Parts:** A 0.3, B 0.3, C 0.4.
**Network:** allowlist: api.openalex.org, api.unpaywall.org, api.crossref.org, doi.org, arxiv.org, export.arxiv.org, git-scm.com, www.sqlite.org, martinfowler.com, www.cidrdb.org, www.usenix.org, dl.acm.org, engineering.linkedin.com
**Exclusive:** no
**Touches:** docs/design/, docs/decisions/, docs/evidence/sel091/, state/
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: SEL-079's RESULT is on main | check: sh -c "ls cc_tasks/*SEL-079*_RESULT.md"

Glob and read every sibling `*where_the_event_store_lives_is_decided*ADDENDUM*.md`. Read first, in full: SEL-078's and SEL-079's RESULTs, SEL-079's ADDENDUM 01, AD-034's addenda 09, 11 and 19, AD-038-R1, and the two reviews' findings on the lock.

## Part A: the data, completed

1. From every registered repository's event store and git history, by script: per week since the store entered git, the number of `record:` commits and their share of all commits; the seconds each hooked record commit took where recorded; every merge block, stuck entry or refusal whose reason names the store (`ff_refused`, `main_kept_moving`, `union_invalid`, `dirty_tree:event_log`, `event_store`); and every fix whose decision record or task names the store, with its date. Confirm or correct the count of fourteen.
2. List what reads the store and what depends on its being in git: which commands, which gates, which checks at a past commit (a receipt re-run "at that commit"), which consumers in other repositories, the union merge of two branches' appends, and what a fresh clone or a worktree needs from it.
3. Write `docs/evidence/sel091/data.md`: the table, the readers, and one plain paragraph on what the tracked placement has cost and what it has bought.

Acceptance:
- `check: test -f docs/evidence/sel091/data.md` passes.

## Part B: what is already known outside this repository

1. Internal arm across the registered repositories and the library arm, one query at a time, receipts kept.
2. External, held before cited (the operator's standing rule: nothing is cited without a held copy; fetch into seldon's bibliography by its own route, check by first page). Candidates from the coordinator's recall, none held, each to be confirmed by a record or its publisher's page before use: an append-only event log as a system's record (Fowler's "Event Sourcing"; Kreps, "The Log"; Helland, "Immutability Changes Everything", CIDR 2015); git's own documentation of the `merge=union` attribute and its stated limits, of `git notes`, and of keeping data on a separate ref or branch; SQLite's write-ahead log documentation, for a single-writer journal beside a working tree; and whatever the search finds on build or CI systems that keep their run journal inside against outside the repository they build. A host that refuses is listed and not worked around; a source that cannot be held is named as "from recall, not held; not relied on".
3. Write `docs/evidence/sel091/prior_art.md`: for each held source, what it says about where a log of record should live relative to the state it describes, about concurrent appenders, and about merging two histories of one log; quoted from held text only.

Acceptance:
- `check: test -f docs/evidence/sel091/prior_art.md` passes.

## Part C: the decision, and the plan

1. Set out the options the data and the held sources support, at least: (a) the store stays tracked in the working tree, with R43's lock and SEL-079's fast hooks as the standing answer; (b) the store stays in git but leaves the working tree (its own ref, branch or notes) so no working-tree operation meets it; (c) the store leaves git (beside the repository or under the archive root) with a periodic sealed export committed for history; (d) anything the sources name that these miss.
2. For each option, from Part A's readers and numbers: what it removes (which of the fourteen fixes' windows could no longer occur), what it breaks or moves (each reader in Part A step 2), what it costs to build and to migrate five repositories with history kept, what it adds in standing complexity, and how it fails. Say what parallel dispatch at two and above changes in each.
3. Decide. Write the design note with its Prior art section (External and Internal, receipts), the options table, the decision and its reasons, what would show the decision was wrong and how it would be reversed. Record it in the register. Run `seldon prior-art verify` on the note until it passes and commit note, record and verdict ledger as the commit gate requires. If the evidence does not separate two options, say what single measurement would, file the task that takes it, and decide provisionally for the option that is cheaper to reverse.
4. If the decision changes anything, file the first build task (one task, the smallest step that can be reversed, with a test that fails first), and file returns or filings to the consumer repositories for what they must do. If the decision is (a), record which open review findings on the lock then become the standing work and file nothing else.
5. RESULT's first lines, in plain words: the decision, the two numbers that carried it, what it costs, and how to undo it. Write no `for_operator` item; the home page's digest carries the decision.

Acceptance:
- `check: sh -c "grep -q PASS docs/evidence/sel091/verify.txt"` passes.
- `check: sh -c "grep -q '^Recall used' cc_tasks/*where_the_event_store_lives_is_decided*_RESULT.md"` passes.

## What not to do

- Do not move the store, change a lock or edit a hook in this task.
- No citation from memory.
- No FUTURE item, and no SPEC-001 or secrets-standard work (F-030 item 4).
