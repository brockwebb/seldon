# SEL-152 rulings on ten waiting filings (2026-12-06)

**Task:** SEL-152 (`631290e7`). **Read on:** main at `6703611f`. **Form:** SEL-105's (`docs/evidence/sel105/rulings.md`).

**How each was searched.** Each id8 and each filing's stem was searched across `cc_tasks/`, in this worktree and in the
primary checkout. No task other than the filing itself and SEL-152 names any of the ten id8s. Three tasks name a stem
in passing, and none of them does the filing's work:
- SEL-122 cites filing 4 as the reason it exists;
- SEL-129 names filing 7's stem in its RESULT;
- SEL-134 names filing 3's stem in its RESULT.

`git log` on main since 2026-12-03 was read for each named function. The code each filing names was then read as it is
on main.

**Limit.** The task allows at most four fix tasks, each at most 1.8M. Fix tasks went to the four filings with the most
measured harm: 1, 4, 6 and 8. The other four still-live filings (2, 5, 7 and 10) are ruled **fix, not yet filed**.
Each carries its design here, so the next check-in can file it without re-reading.

**Spend basis for every fix task.** Fourteen SEL RESULTs from 2026-12-04 and 2026-12-05 (SEL-130 to SEL-158) record
75k to 306k tokens at their last Part boundary. Their estimates were 0.4M to 0.9M, about three times the actuals.
Registration's build reference class (377 tasks) has a median of 226k and an 80th percentile of 351k. The four tasks
are sized at 0.25M to 0.35M.

## Summary

| # | id8 | Ruling | Points to |
|---|---|---|---|
| 1 | `7e62621f` | fix | SEL-168 (`40ce083c`) |
| 2 | `4a5a4b5f` | fix, not yet filed | open (design below) |
| 3 | `46a80497` | fixed already | SEL-134, `166c7a02`; closed |
| 4 | `dc4c5ad8` | fix | SEL-165 (`774ce354`) |
| 5 | `6414b62a` | fix, not yet filed | open (design below) |
| 6 | `cdeb2ec7` | fix | SEL-166 (`21c38a01`) |
| 7 | `c5d8f1b8` | fix, not yet filed | open (design below) |
| 8 | `61723744` | fix | SEL-167 (`befda1af`) |
| 9 | `56845f7b` | fixed already | SEL-130, `5f157984` (AD-036-R44, R45); closed |
| 10 | `c9b931e4` | fix, not yet filed | open (design below) |

## Filing 1 `7e62621f`: a registered task's spec can be edited by any branch and only the victim's merge refuses it

**Read.**
- `seldon/commands/cc.py` `_split_spec` and `_spec_hash` (lines 59 to 94): the hash covers everything above the
  first Findings, RULING or ADDENDUM heading, headers included.
- `seldon/commands/dispatch_worktree.py` `_spec_modified` (line 2050): it is read only for the merging task's own file.
- `_undeclared` (line 2343): it lists a write to another task's file in `undeclared_writes` and refuses nothing.
- Nothing re-records a spec hash after registration.
- There is no amend path. A `grep` for any setter of `file_hash` outside registration finds none.

**Measured.** There are 11 instances of `merge_blocked:spec_modified` (factory's class lookup, ADDENDUM 02). In the
three this filing records, the blocked sessions had worked:
- 6,382 s (SQ-186);
- 7,091 s (REVIEW-011-F1);
- a finished DIAG-007.

ADDENDUM 02's instance was made in obedience to seldon's own `**Prior art:**` advice (AD-036-R47, SEL-130).

**Ruling: fix**, by the filing's item 3 as ADDENDUM 01 and 02 widened it. Task: **SEL-168** (`40ce083c`; written as SEL-164, renumbered at registration under AD-038-R18 because another checkout took 164).
- A merge round refuses, by name and before its fast-forward, any branch whose write set changes the spec region of
  any registered task's file. The reason is `foreign_spec_modified`, and it names each file and task. This covers
  headers and body alike. It also covers the branch that registered the task, because the registration recorded the
  hash.
- The refusal reaches the session that made the edit, while it can still revert it, instead of the victim hours later.
- `seldon go`'s listing of tasks with recall hits and no `**Prior art:**` line (SEL-130) says that the line is added by
  an addendum or by supersede and re-file, never by editing the registered file.

**Items 1 and 2 are declined.**
- `Touches` and `Exclusive` are the agreed write set. The merge reads `Touches` as the declaration that
  `undeclared_writes` is judged against, so they are part of the agreement and are not outside it.
- The recorded amend path already exists: supersede and re-file (`seldon task supersede`). Factory's coordinator
  procedure already uses it.

**What would reopen items 1 and 2:** a measured case where supersede and re-file costs more than the edit it replaces.
For example, a scheduling change needed on a task already `in_progress`.

## Filing 2 `4a5a4b5f`: registration recall prints a failure-class arm above its hits

**Read.**
- `seldon/core/recall.py` has no failure-class key. A `grep` for `failure_class` across `seldon/` finds nothing.
- Recall finds earlier work by the task ids a task's text cites. So a filer that writes factory's `**Failure class:**
  ... seen before: N (ids)` header already gets those ids' RESULTs as hits. SEL-152's own registration did: "why: the
  task cites SEL-144".
- A filer without that header gets no class arm. That covers a review's follow-up, another repository's session, and a
  hand filing.

**Ruling: fix, not yet filed**, because of the four-task limit. The harm is a missed earlier fix, not a failure that
has happened, and factory's own filers already write the header.

**Design for the filing task.** Seldon does not read factory's `state/` file: a producer reading one consumer's state
couples them. Instead, recall gains an optional configured command arm, the same shape as SEL-130's `filing_look`
(AD-036-R47):
- `recall.failure_class.command` in `seldon.yaml`, default none. Factory's value is its `failure_classes.py lookup`.
- Seldon runs it on the task's `Touches` paths, the test files it names and the reason codes it names. The run is a
  child process, bounded by `recall.failure_class.timeout_s`.
- It prints at most `recall.failure_class.classes_shown` blocks of five lines above recall's hits, and "first" on a
  miss.
- It is read-only and never refuses.
- Expected Spend is 0.3M or less.

**Not declined.** The filing's own test for a decline is "seldon's recall already surfaces a class's earlier fixes by
these keys". Recall does that only by cited ids, not by paths, test files or reason codes.

## Filing 3 `46a80497`: registration should refuse a check that runs the declared gate_record command

**Read.**
- SEL-134 (`166c7a02`, merged 2026-12-04) added `stations.DirtWatch`. The Stop gate now reads the tree's dirt after
  the scoped gate and after each Part check, and names the check that wrote a path.
- A check that runs `kitpass record-pass` and appends to `kit/ledger/passes.jsonl` is therefore refused at the Stop,
  while the session is alive and can commit the line. Squiddy's R-352 then makes the next run write nothing.
- SEL-134's RESULT, section "For squiddy", gives this answer. Its return could not be filed to squiddy because one
  return serves one consumer (AD-036-R36).

The filing itself says: "Either of the two closes the case SQ-177 leaves open: registration keeps the writing check
out, or the Stop gate judges the tree after its checks have run." Its own test of success includes "Or the Stop gate
reports the uncommitted line before the merge round does."

**Ruling: fixed already**, by SEL-134 (`67bf01a4`, commit `166c7a02`). Closed with `seldon task close`.

The registration refusal is not built. SEL-134's RESULT records why: it would save at most one Stop round, and
SEL-146 already refuses shell forms in every project.

**What would reopen it:** a squiddy merge refused `uncommitted_changes: kit/ledger/passes.jsonl` on a launch made
after `166c7a02` reached squiddy's seldon. A refiling that wants the one-round saving should ask for a
project-declared list of writing commands, as the filing itself suggested.

## Filing 4 `dc4c5ad8`: the breaker reading matches its own text inside a tool result

**Read.**
- `seldon/commands/dispatch.py` `_classifier_reading` (line 2256) is still `QS.CLASSIFIER_BREAKER_TEXT in text` over
  the whole log from the launch offset.
- `seldon/core/interruption.py` `classify` (line 212) is not consulted before the breaker is.

**Measured here.**
- Across `logs/dispatch/*.log` in seldon's primary checkout, the breaker text occurs in 63 logs as a `user`
  (tool_result) record and in 3 as an `assistant` record. It occurs in none as a `result` or `system` record, and in
  none as a plain line (`breaker_reading.py` beside this file, output `breaker_reading.txt`).
- seldon's store holds 5 `dispatch_finished` with outcome `classifier_breaker`: `eadf9e03`, `881f8fce`, `729a80ba`,
  `8315cc7a` and `a11a308e`. SEL-110 (`a11a308e`) had zero `classifier_block` events.
- So no recorded classifier_breaker in seldon is shown to have come from the CLI's own record, and SEL-110's
  certainly did not.

**Ruling: fix.** Task: **SEL-165** (`774ce354`).
- The breaker is read only from records the CLI writes: the `result` record or a `system` record, or a
  non-JSON line of the CLI's own stderr. It is never read from `user` or `assistant` content.
- A finish that `interruption.classify` reads as interrupted (transport evidence, such as `api_error:
  connection_failed`) is classed `interrupted` ahead of the breaker.
- The session finds the CLI's real breaker record first: from a real log, if any repository holds one, or from the
  CLI's documentation (network for that read is allowed). It does not guess the record's shape.
- It re-classifies the five past finishes read-only and records which of them were false.

## Filing 5 `6414b62a`: registration warns of a c7 refusal that the sealed store makes impossible

**Read.**
- `seldon/commands/cc.py` line 1882 excludes only `untracked`, `nothing_to_commit` and `clean` from the warning.
  `_commit_registration_lines` returns `store_not_in_tree` by design (line 780, SEL-096, AD-040-R1).
- `seldon/mcp_server.py` line 1735 has the same exclusion list and the same text.
- `seldon/core/handoff.py` line 1216 has the same text, which the fix should check.
- `seldon/core/returns.py` line 728 returns the same reason.
- No commit since 2026-12-03 changed any of these lines.

**Ruling: fix, not yet filed**, because of the four-task limit. Its harm is one check-in's investigation and a false
belief. No work was lost.

**Design for the filing task.**
- Add `store_not_in_tree` to the excluded reasons at `cc.py:1882` and `mcp_server.py:1735`, with one plain line:
  "event lines: in the sealed store (AD-040-R1), nothing to commit".
- Read `handoff.py:1216` and `returns.py:728`'s callers for the same false consequence.
- Test that a registration in a project whose store is out of the tree prints no c7 warning, by CLI and by MCP.
- Expected Spend is 0.15M or less.

## Filing 6 `cdeb2ec7`: the session fixture that removes its own basetemp unlocks another session's

**Read.**
- `tests/pytest_basetemp.py` (unchanged since `41c9b7df`, SQ-010 ADDENDUM 02 D3.3) calls `shutil.rmtree` on
  `tmp_path_factory.getbasetemp()` at session teardown. That basetemp is a numbered `pytest-N` in the shared
  `pytest-of-<user>` root, and the process is still alive.
- Factory's reproduction (`factory:docs/evidence/fac230/`) shows number reuse:
  - pytest-N is re-created by another session;
  - this session's atexit unlinks the other session's `.lock`;
  - a later cleanup deletes a live basetemp.
- The results were 17 of 40 and 14 of 40 victims, against 0 in the controls. It cost OODA-235's gate 802 errors.

**Ruling: fix.** Task: **SEL-166** (`21c38a01`). The filing asks two questions. Answers:
- **Should seldon's sessions take a basetemp outside the shared numbered root?** Yes. When the user gave no
  `--basetemp`, the session sets one under a private `tempfile.mkdtemp` root, as factory FAC-230 did. pytest and
  xdist give each worker a subdirectory of an explicit basetemp.
- **Should the fixture stop removing the directory?** The fixture still removes the private root at session end,
  because no other session can hold a number in it. It never removes anything under `pytest-of-<user>`.

This keeps SQ-010's disk bound, with no shared-root deletion and no number reuse. pytest's documentation on `--basetemp`
and `tmp_path_retention_policy` is the prior art. FAC-230 is the adopted precedent.

Squiddy has the same fixture. Factory filed it there, and it is squiddy's to fix.

## Filing 7 `c5d8f1b8`: superseding an answering task by its replay drops the filing's return

**Read.**
- `seldon/commands/task.py` `supersede` writes `superseded_by` and the state. It never reads `answers_external`.
- A `grep` for `answers_external` in `seldon/` outside `core/returns.py` finds only the property list at
  `cc.py:1390`.
- SEL-138 (`e50ce6f4`) refuses a second task for one superseded task, but carries no answers.
- SEL-129 closed the one instance (`8f17ed37`) by hand.

**Ruling: fix, not yet filed**, because of the four-task limit. There is one instance, it is closed, and factory's
check-ins now write the header in their replays.

**Design for the filing task.** Factory's form 1, for the reason factory gives: it holds at the point of supersede,
whoever wrote the replay, and it reads no prose.
- `task supersede --superseded-by X` merges the superseded task's `answers_external`, and the filing refs its
  `**Answers:**` header resolves to, onto X with `returns.merge_answers` and `record_answers` (SEL-082).
- It prints what moved.
- X's `cc complete` is then refused `return_unfiled` until the return exists (AD-036-R16).
- Test it with a planted answering task superseded by a replay with no header.
- Expected Spend is 0.25M or less.

The task suggested pairing this filing with filing 9. Filing 9 is fixed already (below), so this one stands alone.

## Filing 8 `61723744`: a Stop gate whose checks did not run says pass, nothing announces it, and `! cmd` registers

**Read.**
- `seldon/core/stations.py`:
  - `stop_gate` still leaves `unrunnable` out of `failed` (docstring at line 1915);
  - the huddle for an unrunnable check is opened only by the milestone inspection (lines 2193 to 2197);
  - the supervisor makes that inspection only while the session runs.
- No field on `dispatch_finished` counts unrunnable checks. A `grep` for `checks_unrunnable` finds nothing.
- SEL-072 already keeps an unrunnable check from being merge evidence (`dispatch.py` line 2303). AD-034-R26 already
  blocks a no-gate project's zero-evidence finish as `ungated`.
- `stations.shell_syntax("! grep -q x f")` returns `[]` on this tree, run in this session. So SEL-146's
  every-project refusal does not catch a leading `!`.

**Ruling: fix.** Task: **SEL-167** (`befda1af`).
1. The finish reads the launch's last `stop_gate`. It records `checks_unrunnable` (each command and part) and
   `parts_with_no_check_run` on `dispatch_finished`, and opens the huddle that `stations.py` line 969 promises, after
   the session has exited. The notify line names the count.
   - There is no new merge stop. In a project with a gate, the gate is the evidence. In a project without one, R26's
     `ungated` already refuses. That answers the question the filing left to seldon.
2. `stations.shell_syntax` names a leading `!` as kind `bang`. POSIX Shell Command Language section 2.9.2 makes `!` a
   reserved word that negates a pipeline. The refusal names its two ways out: `sh -c "! ..."`, or the test inverted
   (`grep -q` replaced by a command whose exit says absence).

**Filing 3** was suggested as a pair. It is fixed already, so SEL-167 names only `61723744`.

## Filing 9 `56845f7b`: an addendum merges with no family verdict, and the citing task is held

**Read.** SEL-130 (`67bfa8c1`, commits `0e22cbff` and `5f157984`, merged 2026-12-04) built AD-036 ADDENDUM 25
(`docs/design/AD-036_ADDENDUM_25_the_gate_acts_where_a_note_is_written.md`):
- **R44:** a task that cites a note is never held for that note's verdict. c14 was removed from
  `seldon/core/dispatch.py::evaluate`, and `first_refusal_reason` has no c14 branch. `governing_unverified` is now a
  listing, "listed (not a hold)".
- **R45:** an unverified family is listed in `seldon go`'s `## Prior-art backlog`, and there is no verdict work by
  default (`dispatch.verdict_work.enabled` defaults to false).
- **R43:** the gate acts where a design is written (the commit gate and R37). This is unchanged by deliberate ruling.

Every harm the filing measured came from the hold, the verdict work and its queue position: 8.9 h, 13.9 h, and four
tasks at 15.9 h to 18.4 h. All of that is removed. The filing's items:
- **Item 3** (verdict work in the queue): moot.
- **Item 4** (the stall point): moot.
- **Item 5** (the filed text's route): moot.
- **Item 1** (refuse at the author's Stop gate): ruled the other way by R45, which reports a stale verification and
  does not block it. Its prior art is OpenFastTrace's "Outdated" coverage, cited in ADDENDUM 25.
- **Item 2** (`seldon verify` saying "Prior art passes"): the refusal it would contradict no longer exists, and the
  family is listed in the backlog.

**Ruling: fixed already**, by SEL-130 (`5f157984`, AD-036-R44 and R45). Closed with `seldon task close`.

**What would reopen it:**
- a task refused or held for a cited note's verdict on main after `5f157984`; or
- a measured case where a family listed in the backlog caused a wrong build that a Stop-gate refusal at authoring
  would have prevented. That would be grounds to amend R45.

## Filing 10 `c9b931e4`: adoption leaves the merge gate out silently, and the first zero-evidence finish is blocked `ungated`

**Read.**
- `seldon/core/adopt.py` `questions` (line 101) asks for three keys and never for a gate.
- `plan` writes `gate_command` only from an answer (line 147).
- `seldon/commands/go.py` prints "Gate: no gate command" as a description.
- No commit since 2026-12-04 changed `adopt.py`. The last change was `cb916861`, SEL-114.

**Ruling: fix, not yet filed**, because of the four-task limit. Factory FAC-240 already names such a repository in its
spec check. The two repositories in the state now (ai-readiness-kg and arnold) are not launching.

**Design for the filing task.** Both of the filing's asks; no refusal. FRICTION-002 stands.
- `questions` asks `gate_command`, with "none" as an explicit answer that the block's comment records.
- Adoption, and `--enable`, print one line when the block has neither `gate_command` nor `gate_record`. The line names
  what will be blocked (`ungated`, AD-034-R26) and what clears it: declare `dispatch.gate_command`, then `seldon
  dispatch redrive`.
- `seldon go`'s Gate line becomes a warning while `dispatch.enabled` is true and both keys are absent.
- Expected Spend is 0.25M or less.
