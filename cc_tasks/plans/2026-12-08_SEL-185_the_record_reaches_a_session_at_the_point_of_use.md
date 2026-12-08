# Plan: the record reaches a session at the point of use (AD-036-R52 to R57)

**Date:** 2026-12-08. **By:** SEL-185 (task `7ac6bf92`). **Decision:** AD-036 ADDENDUM 27.
**Evidence:** `docs/evidence/sel185/`.

**Use.** The coordinator files these one at a time, in this order, each as its own seldon task. This plan files
nothing. After each item lands, re-read its readings before filing the next: a landed item changes the baselines of
the ones after it.

**Every item:**

- writes its failing test first;
- puts each rule in seldon's recall module, tested as a rule (AD-041-R5);
- states its prediction before its first change;
- adds no store;
- adds a sensor and never a stop.

Sizes are SEL-180's and SEL-178R's shape: S ≈ 0.3M tokens, M ≈ 0.6M, L ≈ 1M.

## Prerequisites (built elsewhere, cited)

- **P1. SEL-178R's follow-ups.** These are `seldon_go` with a handoff and a `seldon_recall` MCP tool in
  `seldon/mcp_server.py`. A Desktop coordinator reaches R49 and R50 only through them (ADDENDUM 03 item 2).
- **P2. `prior_art.internal.record_include` in `seldon.yaml`.** This is SEL-178R's "For factory" item 1. Until it is
  set, R49 and R50 search the design tier only.

## 1. A lesson in the register, pushed at launch. Size: M. (The smallest thing that pushes something real to a dispatched session.)

- **What.**
  - `kind: lesson` in the register, validated beside `catch` (`seldon/core/decisions.py`). It carries `applies_to`
    (`session`, repository paths, command names, error texts) and its source quote with a hash.
  - `seldon decision lesson` writes one, as `operator-catch` writes a catch.
  - In the recall module, a rule picks the active lessons with `applies_to: session`, or with a path the task touches.
    `task_prompt_block` prints them in the launch prompt under their own heading, at most `recall.top_n`.
  - They are recorded in the existing `recall_listed` event.
- **Seed.** Three lessons filed by hand from the record:
  1. The worktree guard's refused shapes, with the workaround. The source is the memory note on guard shapes plus
     `demand.md`.
  2. A check runs without a shell. The source is seldon SEL-110 and factory `scripts/lessons.yaml`'s
     `check_unrunnable:missing_file` disposition.
  3. A RESULT takes the task's full stem. The source is factory `scripts/lessons.yaml`'s `session_failed:no_result`
     disposition.
- **Tests first.**
  - A lesson record validates; a lesson without `applies_to` is refused by name.
  - A session-scoped lesson appears in the launch block. A superseded or deprecated lesson does not, and still
    appears in `seldon decision show`.
  - A lesson binds no task (`bind` skips it, as it skips a catch).
- **Prediction (H2).** Session-attributable class repeats fall from 10.1 to at most 7.0 per 100 launches over the
  14 days after it lands. *Refuted* at 9.5 or more. Read with `docs/evidence/sel185/tools/demand.py`.

## 2. Which event a refusal fires, measured. Size: S.

- **What.** In a scratch repository, a `claude -p` session with logging hooks on `PreToolUse`, `PostToolUseFailure`
  and `PermissionDenied`. Each refused shape is driven once:
  - the CLI worktree guard (compound git, heredoc naming git, `cd … &&`);
  - seldon's tool-gate deny-path;
  - a plain tool failure (`Exit code 1`).

  For each, record which event fired and whether `additionalContext` from that event reached the model.
- **Why.** The hooks reference says a permission denial fires `PermissionDenied`, not `PostToolUseFailure`. The most
  frequent re-hit (73% of failed calls) is a refusal, and which kind of refusal is unmeasured.
- **Test first.** None in seldon. This is a measurement. Its output is a table in `docs/evidence/`.
- **Prediction.** Seldon's tool-gate refusals arrive as `PostToolUseFailure` with the hook's error text. The CLI's
  worktree refusals fire one of the two events. *If neither event fires for a shape,* that shape's lesson is carried
  by the refusing gate's own message (seldon's tool gate owns its text), and item 3's trigger does not listen for it.

## 3. The per-launch index, the failure push, and the push record. Size: L.

- **What.**
  - The recall module builds `key → lines` when it writes the launch prompt: error texts from the active lessons that
    carry them, and paths for item 4. It writes the index beside the session's log.
  - A standard-library reader runs on `PostToolUseFailure` and on `PermissionDenied`, as item 2 found. It is placed by
    `_session_settings` (`seldon/commands/dispatch.py`). It looks up every recorded error text of at least
    `recall.push.min_error_chars` characters inside the failure's text, pushes each lesson once per session as factual
    `additionalContext`, and appends one line per push, or per failure to read, to the per-launch file.
  - At finish, the dispatcher folds that file into one audit-only `recall_pushed` event.
  - It adds the config keys `recall.push.*`.
- **Tests first.**
  - A rule test builds the index from three lessons and checks the keys.
  - A reader contract test feeds a payload on stdin and checks the JSON it returns, the line it appends, and that it
    exits 0 and records a missing index.
  - A whole-pass test: a launched stub session's failure yields a `recall_pushed` event naming the lesson.
  - A test that the reader imports nothing from `seldon`.
- **Prediction (H1).** Of sessions pushed the guard lesson after a refusal, at most 50% hit the same signature again,
  against 77% before. *Refuted* at 70% or more over the first 100 such sessions. If the guard is fixed at its cause
  first, the reading moves to the next re-hit signatures in `demand.json`.

## 4. The edit push, with staleness. Size: M.

- **What.**
  - The index also carries `path → lessons`.
  - The reader runs on `PreToolUse` for `Edit|Write|MultiEdit|NotebookEdit`.
  - A lesson whose quoted lines are not in the file in the session's tree is pushed set apart under "not in the code
    now" (R56). The check is done by the reader, against the quote the index carries.
- **Tests first.**
  - A rule test: a path lesson is chosen and a lesson for another path is not.
  - A contract test: a quote that is present is pushed as current, and a quote that is gone is pushed marked.
  - The same lesson is not pushed twice in one session.
- **Prediction (H4).** At least 5% of the first 200 edit pushes are followed by use: the lesson id named in
  `Recall used:`, or the source opened after the push. *Below 5%,* the edit moment is withdrawn by a new addendum.

## 5. Capture from the RESULT. Size: M.

- **What.**
  - A RESULT's `## Lessons` lines follow one grammar: statement; `applies to`; `because`; `quote`; and optionally
    `supersedes` or `refines`.
  - The merge (`finish` or `cc complete`) files each line as a lesson record by code.
  - A same-key line that names neither is filed and listed as a same-key pair, never refused.
  - The task template gains the optional section.
- **Tests first.**
  - The grammar parses and a malformed line is reported by number.
  - A merge files a record per line.
  - `supersedes` retires the old record with the line's reason.
  - A same-key pair is reported and nothing is refused.
- **Prediction.** At least 20% of RESULTs merged in the 14 days after it lands carry one or more lessons. *Below 5%,*
  capture by RESULT is not working, and the next task reads why before anything else is built.

## 6. The readings, shown. Size: S.

- **What.**
  - `seldon go` shows the ADDENDUM 27 section 5 readings: lessons held, retired and stale; pushes per session by
    moment; use after push; re-hits after push; class repeats per 100 launches.
  - `docs/evidence/sel185/tools/demand.py` is promoted to a scheduled reading, as SEL-175's reach record was.
- **Test first.** `seldon go`'s JSON carries the readings only when the register holds a lesson. The key set pinned
  by `tests/test_go.py` is unchanged without one.

## 7. The coordinator in Claude Code (factory's). Size: S for seldon's part.

- **What.**
  - A recipe for a factory coordinator run in Claude Code: a `SessionStart` command hook in factory's own
    `.claude/settings.json` that runs `seldon go --brief <latest handoff>`; R50 when it asks; items 3 and 4's readers
    if factory chooses.
  - seldon's part is the reader's packaging, so that a non-dispatched session can name it.
- **Prediction (H3).** Class A and B fall from 2.2 to at most 1.0 per coordinator-day over 10 coordinator-days.
  *Refuted* at 2.0 or more.
