# AD-034 ADDENDUM 41: a project with no merge gate is told before a session is spent, and an `ungated` refusal says what ran and what clears it

**Date:** 2026-12-12. **Status:** Accepted. Decided in the task that builds it, SEL-232
(`cc_tasks/2026-12-12_SEL-232_filing_c9b931e4_is_answered_a_project_that_dispatches_with_no_merge_ga.md`, task
`d427813d`, filed by seldon DIAG-009). Its Part A step 5 asks for this addendum. The operator may override it
afterwards.
**Answers:** factory filing `c9b931e4`, with SEL-152's ruled design (`docs/evidence/filing_rulings_2026_12_05/rulings.md`,
"Filing 10") and DIAG-009's conditions 2, 3 and 4.
**Reads, does not amend:** AD-034-R26 (nothing merges without recorded evidence that a gate passed), as amended by
ADDENDUMs 17, 18 and 19 (a Stop gate check is evidence only when it begins with a declared evidence command).
FRICTION-002 (a project need not declare a gate). AD-038-R7 (a block's stored reason).
**Numbering:** ADDENDUM 40 (SEL-214) is the last on main; this takes 41 and its rule R67 (R66 is ADDENDUM 39's D7).
**Code:**
- `seldon/core/dispatch.py`: `has_merge_gate`, `no_merge_gate_line`, `evidence_commands_words`, `finish_merge_reasons`,
  and `held_remedy(merge_reason=, evidence_commands=)`.
- `seldon/commands/dispatch_worktree.py`: `merge_gate_notice`, `ungated_why`, and the `ungated` block in `_merge`.
- `seldon/core/adopt.py`: `questions` asks `gate_command`, and `NO_GATE_ANSWER` / `NO_GATE_NOTE` record "none".
- `seldon/commands/dispatch.py`: `dispatch adopt` prints the line, and `_held` reads the merge reason.
- `seldon/commands/project.py`: `project new --dispatch [--enable]` prints the line.
- `seldon/commands/go.py`: the Gate warning.
- `seldon/commands/cc.py`: `_merge_gate_notice` and the `merge_gate_notice` property.

**Tests:** `tests/test_a_project_with_no_merge_gate_is_told.py`,
`tests/test_an_ungated_refusal_says_what_ran_and_what_clears_it.py`.
**Evidence:** `docs/evidence/no_merge_gate_notice/` (`replay.md`, `replay.jsonl`, `monitor_baseline.jsonl`,
`red_on_6dd084f9.txt`, `tools/replay.py`, `tools/monitor.py`).

## 1. Why

DIAG-009 read nine `merge_blocked: ungated` finishes in nine tasks. Every one was in a repository whose main declared
neither `dispatch.gate_command` nor `dispatch.gate_record`. Four of them (ai-readiness-kg AR-005, AR-006, AR-007 and
AR-009) came after the cause had been stated. Those four sessions spent 1,021,705 tokens before their merges were
refused.

Registration knew both facts, the task's checks and the project's block, and compared neither. The only words
anyone got came after the session: a refusal that said "no Stop gate check ran" beside `checks_run: 3`, and a hold
whose remedy was a redrive. A redrive launches the same checks against the same main and blocks the same way.

## 2. Prior art

Seldon's own record comes first.

- **SEL-152's ruling on filing 10.** This is the design: `questions` asks the gate, with "none" an explicit answer;
  adoption and `--enable` print one line; `seldon go` warns. It also says: no refusal, FRICTION-002 stands.
  *Followed* in full.
- **SEL-052's RESULT, lines 195 to 199.** "a plain redrive would block `ungated` again. What clears it is a gate".
  *Followed:* the hold's remedy for `ungated` no longer offers a redrive alone.
- **factory DIAG-011, and FAC-240's `docs/evidence/no_merge_gate/replay_evidence.md`.** The same reading, confirmed by
  test.
- **`evidential_check`'s docstring.** Fail-safe defaults (Saltzer and Schroeder 1975). *Followed:* the notice calls
  `evidential_check` with the project's templates, so evidence has one definition, read at registration and at the
  finish. What counts as evidence is unchanged.
- **RFC 9457, Problem Details for HTTP APIs** (it obsoletes RFC 7807, which `held_remedy` cites). A problem's `detail`
  is specific to the occurrence and helps the client correct it. *Followed:* the refusal's words now depend on what
  the Stop gate ran, and the line, the notice, the refusal and the remedy each name what clears the block.
  **Requires verification:** asked of the Library (`library.py find "RFC 9457 Problem Details for HTTP APIs"`, and
  `"problem details"`) on 2026-12-12. Both returned 0 works and 0 shelf copies. Not fetched; the task's Network is
  `none`.
- **Shore 2004, "Fail Fast", IEEE Software 21(5).** Report a fault where it can first be seen, not where it does
  harm. *Followed:* the notice is said at registration, at zero tokens, not after the session's merge.
  *Departed:* Shore's fail-fast stops; this notice does not. The task forbids a refusal (FRICTION-002; AD-034-R26
  stands), and `fixing-a-fault` says a change adds a sensor by default. **Requires verification:** asked of the
  Library (`library.py find "Shore Fail Fast IEEE Software 2004"`, and `"fail fast"`) on 2026-12-12. Both returned
  0 works. Not fetched.

## 3. Ruling

- **AD-034-R67. A project with no merge gate is told so before a session is spent, and an `ungated` refusal says
  what ran and what clears it.** When main's `dispatch` block declares neither `gate_command` nor `gate_record`,
  seldon says so in one line, beginning `no merge gate:`, in four places. The line names what will be blocked
  (`ungated`, AD-034-R26) and what clears it.
  1. `dispatch adopt` and `project new --dispatch [--enable]`. Adoption asks `gate_command`; "none" is an explicit
     answer, which the block's comment records.
  2. `seldon go`, as a Gate warning, while `dispatch.enabled` is true.
  3. A task's registration, when dispatch is enabled and none of the task's checks is merge evidence by
     `evidential_check` with the project's templates. Filings and hand-launched tasks are excluded. The notice is
     recorded on the task's `artifact_created` as `merge_gate_notice`.
  4. An `ungated` refusal. Its words say whether the Stop gate ran no check, ran checks none of which begins with an
     evidence command (giving the count and naming the evidence commands), or ran evidence checks that the round did
     not take. The hold for a block whose finish records merge reason `ungated` names a gate on main, or a task that
     carries the kept branch with an evidence check, and never a redrive alone.

  Nothing is refused for a missing gate. What counts as evidence is unchanged. A branch's own `seldon.yaml` never
  supplies the gate its merge runs. **The number that shows this worked:** `ungated` finishes in any registered
  project whose task's registration recorded no notice. It is read from the event stores by
  `docs/evidence/no_merge_gate_notice/tools/monitor.py`. Expected: zero from the day this lands. The baseline, all
  before it, is 9 of 9.

### The two texts, as they now read

These are `dispatch_worktree.ungated_why`, over AR-005's and AR-009's recorded finishes (`replay.md`, hypothesis 2).

- **No check ran** (AR-005, `checks_run: 0`): "no Stop gate check ran, no re-gate ran and no pass record is declared,
  and the project declares no `dispatch.gate_command` to run. What clears it: a check that begins with an evidence
  command (`pytest`; `dispatch.evidence_commands`), or `dispatch.gate_command` declared on main"
- **Checks ran, none evidence** (AR-009, `checks_run: 3, checks_evidential: 0`): "the Stop gate ran 3 check(s) and
  none begins with an evidence command (`pytest`; `dispatch.evidence_commands`), so none is merge evidence; no re-gate
  ran and no pass record is declared, and the project declares no `dispatch.gate_command` to run. What clears it: a
  check that begins with an evidence command (`pytest`; `dispatch.evidence_commands`), or `dispatch.gate_command`
  declared on main"

### How the hold reaches the merge's reason

The block reason the graph stores (`commands.dispatch.block_reason`, AD-038-R7) is `dispatcher: merge_blocked (exit
0; log ...)`. It carries the finish's outcome, not the merge's reason. `_held` reads the event store once per pass
that rings. `finish_merge_reasons` takes each ringing task's last `dispatch_finished` and returns its `merge.reason`,
which it passes to `held_remedy`. The ring's payload records it as `merge_reason`. The stored block reason is
unchanged.

## 4. What the replay found (`replay.md`)

- **Hypothesis 1.**
  - Against main's block: the class prints the notice 4 of 4, as predicted.
  - Against AR-009's branch block: the class prints none (0 of 4), as predicted.
  - The three beside the class print 1 of 3, where 0 of 3 was predicted. **The pre-registered count differs.** The
    one is AR-008. Its registration read the file's first commit, which had no `check:` line; the pytest check was
    committed ten minutes after the registration.
  - So the notice was true of the file as registered, and the prediction described AR-008's file wrongly. On the
    files the sessions ran, the count is 0 of 3.
  - The task said to stop on a differing count. What was done is in SEL-232's RESULT.
- **Hypothesis 2.** Held. Each text is produced only for its own finish.
