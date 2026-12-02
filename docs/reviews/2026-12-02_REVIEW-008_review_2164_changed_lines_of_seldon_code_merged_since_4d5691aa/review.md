# REVIEW-008: seldon's code merged from 4d5691aa to e32d3b5c, reviewed by a session that did not write it

**Task:** `cc_tasks/2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa.md`
**Method:** factory DN-007 / F-048, harness FAC-63: the diff alone given to a fresh subagent with
`review_prompt_change.md` and `review_prompt_generic.md`; every finding then read against the live line by this
session. Record: `findings.yaml` beside this file. Reviewer's report, verbatim: `reviewer_part1.md`.

## Coverage

- `git merge-base --is-ancestor e32d3b5c0f0b169d81a59415d348c62c92c4e069 main` held (exit 0).
- `git diff --no-renames 4d5691aa e32d3b5c` over the task's counted globs, less its exclusions: **2164 changed lines in
  49 files**, matching the task's count. The range is SEL-081 (one store path, a bounded store lock), SEL-082 (return
  closure provenance, LazyGroup reads), SEL-084 (a missing verdict recorded at registration, AD-036-R37), SEL-085
  (idempotent trace links, `dedupe-links`), SEL-086 (the serial launch's reservation, R9 readings), SEL-087 (the guard
  follows a bare and a wrapped `cd`), SEL-088 (the dispatcher files verdict work, AD-036-R38), SEL-089 (the bulk
  verify scripts) and a lint sweep.
- Under 3,000 lines, so one group: `/tmp/wk_b8x3/change.diff` (3,157 diff lines).
- One fresh general-purpose subagent, prompt in the task's order (scope paragraph naming `CLAUDE.md` and
  `~/GitHub/CLAUDE.md`, the change prompt with the diff path, the generic prompt verbatim): eight lenses run in turn and
  the removed-guard table, 198,374 tokens, 47 tool calls, 6 min 19 s. It did not run the suite (this session did).
- The reviewer noted that `seldon/core/verdict_work.py` on disk is 5 lines longer than in the diff: `6f69cef9` (SEL-095,
  `judge_path`) landed on main after `e32d3b5c`. It reviewed the file on disk; F-01 is the interaction of the two.

## Verification

Each lens finding was read against the live line in this worktree:

- **L2-1, L4-3** (F-01): `held_notes` keys `by_note` by `u["note"]` (`seldon/core/verdict_work.py:125`) and judges
  each with `pa.judge_path` (`:138`), which reads the family's verdict; `plan` keys `filed`, `refused` and
  `exhausted` by member note (`:167-174`); `render`'s Touches names the member (`:252`). Holds on reading. CONFIRMED.
- **L3-1, L4-2** (F-02): run on this snapshot, `controls.simple_commands(cmd, Path('/var'))`:
  `HOME=/tmp/p; cd && cat g/x` and `export HOME=/tmp/p && cd && cat g/x` give `(['cat', 'g/x'], /Users/brock)`;
  `HOME=/tmp/p cd && cat g/x` gives `/private/tmp/p`. `KNOWN_GAP_SPELLINGS` (`controls.py:132`) holds no such entry.
  CONFIRMED.
- **L1-1, L4-1** (F-03): `governing_notes` globs `(project_dir / s.design_dir).glob(f"*{ident}_*.md")`
  (`seldon/core/prior_art.py:2434`), the filing project's own tree. A glob of `~/GitHub/*/docs/design/*AD-036_*.md`
  outside seldon found nothing (2026-12-02), so no consumer is affected today: downgraded from major to minor,
  PLAUSIBLE.
- **L2-2** (F-04): `verdict_work.py:178` counts any state outside `ENDED_STATES` (`:49`) as open. CONFIRMED.
- **L2-3, L4-3** (F-05): `act` calls `file` then `emit` (`verdict_work.py:332-338`); `_emit`
  (`seldon/commands/dispatch.py:383`) calls `append_event`, which can raise `StoreLockTimeout`; `_verdict_work`
  catches, prints and returns (`dispatch.py:2400-2404`). Whether an emit fails after its filing succeeded has not been
  seen; PLAUSIBLE. Class `other`: each extra filing needs a fresh failure of that write, so it is a gap in the bound,
  not spend without one.
- **L2-4** (F-06): `seldon/commands/cc.py:1579-1591` as quoted. CONFIRMED.
- **L2-6** (F-07): `cc.py:1585` calls `gc.verify_missing` with no timeout of its own. Whether a registration has
  blocked a pass was not checked; PLAUSIBLE.
- **L2-5, L7-2** (F-08): run on this snapshot, `event_store_refusal({'event_store': None})` is `None`, and
  `{'event_store': None}.get('event_store', {}).get('path', 'x')` raises `AttributeError`. CONFIRMED.
- **L3-2** (F-09): `_holder_path` (`seldon/core/events.py:203-207`) as quoted. Whether the launchd agent's `TMPDIR` is
  unset was not checked; PLAUSIBLE.
- **L3-3** (F-10): `seldon/commands/go.py:676-680` as quoted. CONFIRMED (note).
- **L5-1** (F-11): before the range `reconcile.py:540` passed `"desktop"`; now `REGISTER_ACTOR` (`:558`), and
  `_commit_registration_lines` filters by actor (`cc.py:741-743`). Whether a concurrent dispatcher line has been
  committed so was not seen; PLAUSIBLE.
- **L5-2** (F-12): `review_findings.py:277-280` as quoted. Declined `wont_fix` (evidence in the record).
- **L7-1** (F-13): `seldon/core/graph.py:86` is `CREATE (a)-[r:{rel_type} $props]->(b)`; that line predates the range.
  CONFIRMED.
- **L7-3** (F-14): `go.py:638-646` compares mtimes, as quoted. CONFIRMED.
- **L8-1** (F-15): `model_call_ceiling` appears only in `scripts/sel089/verify_all.yaml:16` and
  `scripts/sel095/reverify.yaml:17`. Declined `wont_fix` (no paid call to bound).
- **L5-3** (F-16): `scripts/sel084/census.py:34` skips without counting; the nine stores it reads held 0 undecodable
  lines of 127,594 on 2026-12-02. Declined `wont_fix`.

## Classes

No finding is in a class this task may fix (`data_loss`, `unbounded_spend`, `operator_authority`):

- F-02, a guard spelling that passes, is `other`, as REVIEW-003 F-03/F-04, REVIEW-005 F-01/F-02 and REVIEW-007 F-02
  classed theirs.
- F-01 and F-05 make verdict work spend more than its per-note bound, but each extra filing is bounded (by the
  family's member count for F-01, by a fresh write failure for F-05), so neither spends without bound.
- F-10 prints an operator's remedy where an agent reads it; it takes nothing from the operator by itself.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/core/verdict_work.py:125` | held_notes groups c14's rows by member note while it judges each member by its family's verdict (pa.judge_path, verdict_work.py:138, SEL-095), so two held members of one family get two filings, two tokens and two paid verdict tasks for one family's work, with non-overlapping Touches that let them run at once | queued: 2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write |
| F-02 | major | CONFIRMED | other | `seldon/core/controls.py:361` | simple_commands follows a bare cd to ~ read with the hook's own HOME and honours a HOME= assignment only on the cd command itself, so HOME=/tmp/p; cd && cat g/x and export HOME=/tmp/p && cd && cat g/x read cat g/x in the hook's home (run on this snapshot); neither spelling is planted nor in KNOWN_GAP_SPELLINGS | queued: 2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor |
| F-03 | minor | PLAUSIBLE | other | `seldon/core/verdict_work.py:243` | The filed verdict task's Governing line names AD-036 by bare id, which prior_art.governing_notes resolves against the filing project's own docs/design (prior_art.py:2434), so a consumer with its own unverified AD-036_*.md would hold the verdict task on c14; the sel088 test proves the invariant only against seldon's tree. No consumer holds such a note today, so downgraded from major | queued: 2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write |
| F-04 | minor | CONFIRMED | other | `seldon/core/verdict_work.py:178` | plan counts a filed verdict task in any state outside ENDED_STATES as open, so one that stays proposed or blocked keeps its note open indefinitely and the prior_art_work_exhausted escalation to a person never fires | queued: 2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write |
| F-05 | minor | PLAUSIBLE | other | `seldon/core/verdict_work.py:332` | act files and registers the verdict task, then emits prior_art_work_filed in a separate write; an emit that raises (StoreLockTimeout) leaves no record plan reads, and the next pass files the note again outside the per-note bound | queued: 2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write |
| F-06 | minor | CONFIRMED | other | `seldon/commands/cc.py:1579` | The comment says registration records a missing verdict after every refusal, but gc.verify_missing records it before the ledger_paths refusal (cc.py:1591) and the commit's refusal; a refused registration leaves verdict lines that the next pass's commit_leftovers sweeps | queued: 2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write |
| F-07 | note | PLAUSIBLE | other | `seldon/commands/cc.py:1585` | Registration runs prior_art.verify_note synchronously with no bound of its own; one verify has taken over 10 minutes (scripts/sel089/verify_all.yaml), and registration is called from MCP and from the reconciler inside a pass | queued: 2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write |
| F-08 | minor | CONFIRMED | other | `seldon/core/events.py:158` | event_store null passes event_store_refusal (block None returns None) and every reader's config.get("event_store", {}).get("path") then raises AttributeError (run on this snapshot); nine readers still carry the literal default instead of one accessor | queued: 2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor |
| F-09 | minor | PLAUSIBLE | other | `seldon/core/events.py:207` | The store lock's holder record is under tempfile.gettempdir(), which differs between a launchd agent with no TMPDIR and an interactive shell, so a waiter that times out can report no holder while the merge round holds the lock | queued: 2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor |
| F-10 | note | CONFIRMED | other | `seldon/commands/go.py:680` | seldon go's store-lock notice prints launchctl kickstart -k for the dispatcher's label, which ends a running pass and its session, in a briefing every agent reads, without marking it as the operator's step | queued: 2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor |
| F-11 | minor | PLAUSIBLE | other | `seldon/core/reconcile.py:558` | The reconciler now registers Desktop task files as actor dispatcher, so _commit_registration_lines' foreign-line filter (cc.py:741-743) accepts a concurrent dispatcher process's lines as the registration's own and commits them under the message "written by its registration" | queued: 2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor |
| F-12 | note | CONFIRMED | other | `seldon/core/review_findings.py:277` | issue dedupe-links removes every copy of a duplicated trace edge and recreates one stamped with the dedupe's actor and time, so the graph edge no longer says who first asserted it | wont_fix: The graph is a projection of the log (AD-001); plan_duplicate_link_collapse's docstring states the store keeps every link_created and link_removed line so the duplicate's history stays readable, and the trace edges carry no properties (TRACE_RELS comment, review_findings.py:250). Carrying an earlier assertion's actor onto a new event would make the event claim an author it did not have. |
| F-13 | minor | CONFIRMED | other | `seldon/core/graph.py:86` | create_link projects every link_created with CREATE, so a repeated assertion duplicates the edge on every path but plan_trace_writes' read-then-write check (SEL-085); a replay or two concurrent issue update runs still duplicate. The line predates the range; SEL-085 patched one caller of it | queued: 2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor |
| F-14 | minor | CONFIRMED | other | `seldon/commands/go.py:638` | The store-lock notice compares the lease's acquired_at with the st_mtime of the store modules imported by the process running seldon go, so a checkout touching them, or go run from a worktree, gives a false notice | queued: 2026-12-02_SEL-101_the_guard_reads_a_bare_cd_after_a_line_level_home_change_and_the_event_store_has_one_path_accessor |
| F-15 | note | CONFIRMED | other | `scripts/sel089/verify_all.yaml:16` | model_call_ceiling is declared in the one-off SEL-089 run's config and read by no code | wont_fix: The key's own comment says "recorded, not enforced"; the run's only command is verify_argv, seldon prior-art verify, and seldon/core/prior_art.py names no model client (grep for anthropic, openai, messages.create finds nothing), so there is no paid call for a ceiling to bound. The run is finished (docs/evidence/sel089). |
| F-16 | note | CONFIRMED | other | `scripts/sel084/census.py:34` | The SEL-084 census skips undecodable store lines without counting them | wont_fix: Counted on 2026-12-02 over the nine stores the script reads (seldon, squiddy, hazbrief-mcp, ai-readiness-kg, icsp_notebook, arnold, aacps-ai-policy, critical-thinking-ai, factory, 127,594 lines in all) - 0 undecodable lines, so the skip changed no census number; the script is a finished one-off evidence run (docs/evidence/sel084). |
<!-- findings-table:end -->
