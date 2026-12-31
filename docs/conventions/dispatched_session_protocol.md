# Dispatched-session protocol: what a dispatched session appends, and when

**Governing:** AD-037-R6 (a) to (d), R7, R8 (`docs/design/AD-037_in_process_quality_control_for_dispatched_sessions.md`).
**Built by:** QC-002 (`cc_tasks/2026-10-14_QC-002_ad037_r6_four_stations_in_the_dispatcher.md`). Code:
`seldon/core/stations.py`, `seldon/commands/dispatch_stations.py`.

A session the standing dispatcher launched passes four inspection stations. The dispatcher runs the checks; the
session's part is to mark its boundaries on the record, and to halt when a stop is written. `seldon go` prints the
three lines below in every Claude Code session.

## The three lines

1. **At each Part boundary:** `seldon dispatch part-complete --part <name>`. It appends `part_complete` with the
   Part's planned share, the tokens used so far (input plus cache writes plus output, read from the dispatch log's
   stream-json usage) and the wall time since launch, and prints the tokens. **Exit 3 means a stop is written:**
   write the RESULT with what stands and end the session. When the session tries to end, its Stop hook runs the
   `check:` criteria of every Part it declared complete (FRICTION-002 Part C, below); the dispatcher records
   `milestone` with the CPI from that record.
   **A Part left undone on purpose** is never recorded complete. When a redrive would meet the same stop, record it with
   `seldon dispatch part-left --part <name> --reason "<why>"`, and `--carried-by <task>` when a registered task of the
   repository does the rest (AD-037-R39).
2. **After the first unit of a loop the task marks `**First article:**`:** `seldon dispatch first-article --loop
   <name> --output <path>`. It appends `first_article` and waits on the dispatcher's verdict. Continue the loop only
   on exit 0 (`first_article_pass`). Exit 3 is a stop, or no verdict within `first_article_polls` polls (a huddle).
3. **At every other loop boundary:** `seldon dispatch boundary`. Exit 0 continues; exit 3 means a stop is written and
   `andon_halted` has been recorded: halt.

`--task <id or stem>` names the task when `SELDON_SESSION_ID` (set by the dispatcher) does not.

## What every task file carries from QC-002 on

- **`**Parts:**`, required.** Each Part's share of the `**Spend:**` estimate, summing to 1:
  `**Parts:** A 0.35, B 0.25, C 0.25, D 0.15.` Each Part is a heading `## Part <name>: ...`, and its acceptance
  criteria are marked `check: <command>` or `judgment: <why>` (AD-037-R1). `seldon cc register` refuses a task without
  the header as `parts_undeclared`. Tasks registered before QC-002's merge are baseline
  (`docs/evidence/qc002/parts_baseline.txt`).
- **`**Premises:**`, optional.** One line per factual premise:
  `- premise: <statement> | check: <command>` or `- premise: <statement> | judgment: <why no command decides it>`.
  The dispatcher runs every `check:` premise before launch. A false one refuses the launch (`premise_false`) and files
  an Issue naming it; the task waits until that Issue is resolved. `judgment:` premises are listed in the launch record
  for the R2 checker and are not evaluated until QC-003 calibrates one.
- **`**First article:**`, optional.** `**First article:** <loop name>, <check command>` for a loop over units. The
  command is decided by its exit code; `{output}` in it is replaced by the first unit's output path, which is also in
  `SELDON_FIRST_ARTICLE_OUTPUT`.

**A `check:` command must be runnable as written, and exit 0 must mean pass.** "`check: seldon cc register` refuses a
fixture task" is a description: the command exits 2 (usage) and the station records it `unrunnable` and opens a
huddle (QC-002 Part A, the first one recorded).

## What the dispatcher adds and enforces

- **Premise `environment_in_flight`**, on every task: no other project's dispatcher holds its lease on a repository
  this project's environment names (`dispatch.stations.environment_ref`, else `decisions.repositories`). From SQ-015's
  kit pass, where seldon's MODEL-003 merged under a running squiddy session.
- **Stops** (`session_stop`): a failed check at a milestone or first article (`line`), the operator's
  `seldon dispatch stop <task>` (`andon`), and the dispatcher's own disk ceiling, or an operator's `--hard` for FC-32's
  toxic tier (`hard`). Spend is recorded and stops no session: the one spend stop, `spend_kill_multiple`, is off until
  it is set (AD-037 ADDENDUM 18). Nothing is killed by hand. A hard stop not answered by `andon_halted` within
  `reap_after_intervals` poll intervals is reaped by the lease holder (`andon_reaped`).
- **Milestones** (`milestone`, AD-037-R36, SEL-204): a Part's CPI earns every Part whose `part_complete` carries a
  token count no higher than its own, so Parts recorded together get one reading. The dispatcher takes the reading
  once after the session exits and before the merge round; it is a row for R8's chart and opens no huddle. The
  launch's spend signal is `spend_estimate_passed` (SEL-158).
- **Huddles** (`huddle`, FC-29): opened by an unrunnable check or by a first-article wait, with the reading filled
  and cause and gate left open. (CPI below `cpi_huddle_below` opened one until SEL-204 withdrew the line.) Close one with
  `seldon dispatch huddle <task> --id <id> --cause <c> --gate <g>`; `seldon go` lists the open ones.
- **R7's reserve:** `dispatch_launched` records `inspection_reserve` (10% of the estimate). Each `milestone` records
  the inspection actually spent (check seconds, model tokens: zero until QC-003).

## Every task runs in its own worktree, with a completion gate (FRICTION-002, AD-034 ADDENDUM 01)

- **The worktree.** The dispatcher cuts `.claude/worktrees/<stem>` on branch `worktree-<stem>` and launches the CLI
  with `--worktree <stem>`. Claude Code refuses Edit/Write and git aimed at the primary checkout. Work, test and
  commit on the branch, the RESULT included. Do not merge, push or run `seldon cc complete`: the dispatcher merges
  on green and completes the task (AD-034-R5, R6). An unmerged task keeps its worktree and branch
  (`worktree_kept`); a merged one's worktree is removed by the sweep and its branch kept.
- **Scratch goes in `$TMPDIR`** (AD-034-R68). Each launch has a folder of its own there,
  `~/.seldon/tmp/<task code>-<session>`, and the dispatcher removes it with the worktree once the task ends. Put every
  copy, clone, log and script that is not the task's record under it. A path written as `/tmp/...`, `/private/tmp/...`
  or `/var/folders/...` is outside it, and nothing removes what is there; remove such a copy before the RESULT. On
  macOS `mktemp` ignores `$TMPDIR` unless the template names it: write `mktemp -d "$TMPDIR/x.XXXXXX"`. Python's
  `tempfile` and pytest follow it. What a later task needs goes in the repository, never in scratch.
- **A session stops only what it started** (AD-038-R44, ADDENDUM 33). Keep each run's pid and `kill` that pid or its
  group. The tool gate refuses `killall`, a `pkill` and a `kill` fed by `pgrep` or `ps`, unless the call is held to the
  session's own processes: `pkill` with `-P`, `-g` or `-F` before any pattern, or `pkill -f` with one pattern that holds
  `$TMPDIR` or the worktree's path. The refusal prints a start line and a stop line that work. On macOS an option after
  the pattern is one more pattern, which is how one `pkill` ended Neo4j on 2026-12-25. The gate does not read a script
  file, so do not put a `pkill` in one.
- **`seldon dispatch stop-own` stops this session's runs**, or with a pid one of them with all its children (AD-034-R81). It
  never signals another session's process or a helper of the CLI. With no pid it leaves what is in its own shell call's
  process group, and it names what it left. It cannot find a run made only of macOS's own programs once the call that started
  it has ended; stop that one by its group. A run still going when the session ends is not stopped: the finish names it
  (`left_running`), and a session that resumes the task is told to read its output before starting it again.
- **A worktree whose launch left no finish** is read once its task has ended (AD-034-R68). It is removed only when it
  holds nothing: a modified or untracked file, a commit not on main, or a process working in it keeps it, and each pass
  says which.
- **The Stop hook.** `seldon dispatch stop-gate`, installed per launch, runs the declared Parts' checks in the
  session's tree when it tries to end. While one fails, the end is refused and the failing commands come back as the next
  instruction. The session may end (`no_progress`) when a round's output repeats the round before, or when the same rows
  end the same way and nothing was committed since in a clean tree, whatever they printed (SEL-392). Its branch is not
  merged then; the next pass gates it again. A session ending with a RESULT and a declared Part it has not recorded is told once, with each Part's
  command (SEL-298, AD-037-R38); its next Stop does not ask again. In the same way it is told once of the tests its
  branch removed or newly skips that neither the task file, an addendum nor the RESULT says by function name (SEL-363; for
  a test file deleted whole, the file's name is enough). That refuses nothing: the finish records what is left as
  `tests_removed_unsaid`, which means "not said by name", not "said nowhere". No token count ends it. The
  milestone station runs no check of its own, so a failed check is a defect on the record, not a line stop.
- **Auto mode** (seldon). Sessions run with `--permission-mode auto`. Each classifier block is a `classifier_block`
  record (the `PermissionDenied` hook). The CLI's breaker (3 consecutive or 20 total) aborts the session, and the
  dispatcher records a `line` stop of station `classifier` with the classifier's reason. Answer it with
  `seldon dispatch redrive <task>`. Since DISP-002 (AD-034 ADDENDUM 02): a breaker trip whose session exited 0
  with its RESULT committed and its Stop gate passed is merged (`breaker_tripped_merged`), not stopped; launches
  carry `dispatch.allow`'s rules; and seldon itself is back on `bypassPermissions` by the kill rule (section 5).

## A task that answers another repository's filing files its return (SEL-013R, AD-036-R16)

- **The header.** A task that answers a filing from another repository carries `**Answers:** <repo>:<ref>`, where
  the ref is the filing's task number (`hazbrief-mcp:HB-37`), stem or id prefix. Registration resolves it in that
  repository's graph and refuses one that does not resolve (`answers_unresolved`).
- **What a task answers** is what its header names and what its record names (AD-036 ADDENDUM 36). The record gains a filing
  when a session names it with `seldon cc return --answers`, and when this task supersedes one that was to answer it. A
  task with no header can therefore owe a return; the Stop gate then asks for the section below, as for any other.
- **Who filed it.** A filing carries `**Filed by:** <repo>`, where its answer goes, and registration refuses one that
  does not (`filing_unaddressed`, AD-036-R66). For a filing registered before that rule without the line, the answering
  task adds `**Return to:** <repo>` under its `**Answers:**` header (AD-036-R67).
- **The filing's header.** A filing may carry `**Reply wanted:** no`: its filer reads the answer from the record. The
  answer's return is then written closed, with no session (AD-036-R64). Absent, or `yes`, a return is a task.
- **The RESULT's section.** The RESULT holds a `## For <repo>` section: optional header lines at its top
  (below), then what the consumer does with what landed, in steps. The Stop gate refuses a session's end while its
  RESULT exists without this section, or with one the return could not be filed from (AD-036 ADDENDA 25 and 35).
  - **Headers it may set:** `Title`, `Spend`, `Network`, `Exclusive`, `Touches`, `Parts`, `Model`, `Framework layer
    served (DN-005 §5 rule 1)` (written so, to replace the default line), `Found in`, `Dispatch`, and any other the
    consumer requires. Each goes into the return as written. Before the session ends, the consumer's own registration
    checks and settings judge the return, and a refusal names the header, the reason code and the consumer's words.
    `Touches` is a list of paths and never a sentence. Leave it out and the return names its own evidence directory,
    and beside it the paths the consumer names in its own `seldon.yaml` as what the returns it receives write
    (`returns.received_touches`, a list; AD-036 ADDENDUM 37). The return then waits for every task that writes those
    paths. When this return writes none of them, or only some, set `Touches` to what it does write.
  - **Headers it may not set:** `Status`, `Author`, `Returns`, `Answers`, `Kind`. The writer sets the first four, and a
    return is always a task, never a filing.
  - `seldon cc return <task> --dry-run` gives the same judgment at any time and writes nothing.

  Three header lines decide whether the return starts a session, and when:
  - `**Nothing to build:** <reason>`: the consumer has nothing to do. The return is closed at filing. Use it whenever
    that is so, whatever the filing says.
  - `**Edit needed:** <what changes>`: the consumer must change something. The return is a task even when the filing
    says `**Reply wanted:** no`. Without this line such a filing's return is closed and nobody makes the change.
  - `**After:** <task>`: the return waits on that task of the consumer's. Write it only when the work needs it.
- **The return.** Run `seldon cc return cc_tasks/<task>.md` from the session's worktree once the RESULT is written. It
  writes the return task into the consumer's `cc_tasks/`, numbered by that repository's allocator, and registers it
  there, which commits it (AD-036-R12). The return waits on the answering task until that finishes (AD-036-R35) and on
  what the section's `**After:**` names, never on the consumer's other open tasks (AD-036-R65).
  `seldon cc complete` refuses the answering task (`return_unfiled`) until the return is registered and committed. When
  the session did not run it, the dispatcher's merged finish does, from the merged RESULT, and pushes the consumer. A
  finish that cannot file the return blocks the task with the reason instead of completing it.
- **Retired:** a RESULT's "For <consumer>: paste these steps" section, which the operator carried to the consumer
  by hand. The steps now go in the `## For <repo>` section, and the return task carries them. In a repository with
  no dispatcher, or one that is off, the return is registered and waits for someone to launch it by hand. That is
  the repository's own choice: hazbrief-mcp has no `dispatch:` block, so it holds a filed return until it is
  launched.

## Where the dispatcher reads the records

The lease holder (the pass that launched the session) inspects every `poll_interval_s` while it waits. launchd does
not start another pass while that one runs, so the holder is the only inspector for a session it launched. A pass that
finds the lease held by a holder from before QC-002 (no `stations` field in the lease body) inspects in its place and
reaps nothing; `seldon dispatch inspect` runs the same inspection by hand. Worktree sessions (`max_parallel > 1`) are not
inspected yet, which is why AD-037-R9's opt-in stays closed (`stations_live()["worktree"]`).

**A session working in a git worktree (AD-038-R4, FRICTION-001).** Run `part-complete`, `first-article` and `boundary`
from the worktree. The record is written to the PRIMARY checkout's event store (the parent of git's common directory),
where the dispatcher reads it, and carries the session's `cwd` and `branch`; the station runs the Part's checks in that
`cwd`. A check naming a file absent from the tree it ran in is `unrunnable` (a huddle with reason
`check_unrunnable_wrong_tree` when the session's branch holds the file), never a failed check. Merging each Part to
main before its `part-complete`, the workaround for Issue 02d52bc4, is no longer needed, and since FRICTION-002 it
is not possible: the CLI refuses a session's git aimed at the primary.

**A false stop is redriven, not re-issued (AD-038-R2).** `seldon dispatch redrive <task>` walks a blocked task back to
`accepted` with its file, id and history; the dispatcher redrives a wrong-tree or database-outage stop by itself.

**A redriven merge block goes on from its kept branch (AD-034 ADDENDUM 64).** The work is finished and only its merge was
refused, so the redrive's reply says which of these it does:

- **Merges it, with no session.** When the task has no addendum its last session was not given, and a new gate can answer the
  block, the task stays `blocked` and the next pass rebases, gates and merges the kept branch.
- **Goes on in the kept tree.** An addendum, a conflict or a red of the branch's own starts a session there, told why the merge was
  blocked. So file an addendum only when the session has something to do; none is needed to land finished work.
- **Starts in a new tree** when the kept one is gone; the launch record's `not_resumed` says why.

`--regate` asks for the first when the cause was fixed elsewhere and the record cannot show it. `--fresh` asks for the last.
