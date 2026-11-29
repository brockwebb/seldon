# AD-038 ADDENDUM 20: a launch-premise wait ends at its timeout, lane slots act, a Desktop deletion needs a declaration, and the guard reports what it cannot read

**Date:** 2026-11-29. **Status:** Accepted. Implemented by SEL-070
(`cc_tasks/2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say.md`),
from REVIEW-002's findings F-01 to F-05 and F-11
(`docs/reviews/2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0/review.md`).
**Amends:** AD-038-R27 (the launch-premise wait; the code calls it R47), R40 (lane tasks and each other), R44 (the
guard's spellings), R45 (the controls report known gaps). **New:** AD-038-R51 (a Desktop deletion).
**Code:** `seldon/core/stations.py` (`premise_wait_expired`, `WAIT_EXPIRED`, `is_wait_premise`, `review_premises`,
`run_check`'s `timed_out`, `STATIONS_DEFAULTS["premise_wait_timeout_s"]`); `seldon/commands/dispatch.py`
(`_premise_review`, `_premise_wait_expired`, `_open_premise_issue`, `_record_limits`, `seldon dispatch controls`);
`seldon/core/dispatch.py` (`plan_launches`); `seldon/core/controls.py` (`simple_commands`, `_command_reach`,
`_glob_hit`, `PLANTED_SPELLINGS`, `KNOWN_GAP_SPELLINGS`, `try_limits`); `seldon/core/desktop_commit.py` (`_deletable`,
`deletion_refusal`, `registered_source`, `DELETION_REFUSED`).
**Tests:** `tests/test_sel070_part_a.py`, `tests/test_sel070_part_b.py` (each red at this task's base, `2eb32d4`).

## 1. Evidence

1. **F-03. An unrunnable launch premise filed an Issue every pass.** Reproduced by
   `test_part_a_an_unrunnable_launch_premise_over_three_passes_files_one_issue`: three passes over a task whose
   `at: launch` premise names a program that does not exist filed three `premise_false` Issues at the base. Station
   (a) records it `unrunnable` and files an Issue; c13's release (`premise_holds` through `is_wait_premise`) compared
   only the statement, so it read the refusal as an R27 wait and released it; station (a) refused it again.
2. **F-02. A launch-premise wait had no end.** `review_premises` turned a failed `at: launch` check into `waiting`,
   with no Issue, no streak and no timeout, and `run_check` reports a killed check as `fail`, so a hanging check
   waited too. ADDENDUM 18 cites Airflow's sensors in `mode="reschedule"` as the prior art, and those fail at their
   timeout.
3. **F-05. `coordination_lane.slots` above 1 never acted.** Every lane row holds the same `lane_decl` (the lane's
   `writes`), and SEL-062 (REVIEW-001 F-10) checked a lane candidate against `held + lane_held`, so two lane tasks
   always overlapped. The review's probe: `plan_launches([L2], running=[L1], slots 2)` deferred L2 as `overlap`.
4. **F-01. A Desktop session could commit the deletion of any governed record.** SEL-066 (factory 7647be0f) let
   `commit_governed` commit a tracked deletion of any path under the roots, a registered task file, a RESULT or a
   gated AD note included, and every judge (the addendum, register, ledger and secret checks, the pre-commit hook's
   `--diff-filter=ACM`) reads present paths only. factory's own move into `for_operator/done/`, the one case on
   record, does not use this tool (`coordinator_tick.py` `operator_moves_step` commits it with a plain
   pathspec-limited `git commit`, by choice), so nothing depends on the wider admission.
5. **F-04. The guard passed `grep -r` and `find` from a parent and a shell glob, and its controls did not try them.**
   The review ran `controls.refusal` against a stand-in root: `cat .../va*/token`, `grep -r minter <parent>` and
   `find <parent> -type f -exec cat {} +` were not refused. `PLANTED_SPELLINGS` held only the spellings the guard
   was written for, so `limits_tried` reported `ok` over a known gap.

## 2. Prior art

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory and unverified.

### External

- **Sensor timeouts.** Airflow's `BaseSensorOperator` takes `timeout`, default `60 * 60 * 24 * 7` seconds; in
  `mode="reschedule"` the clock runs from the first poke, and the task fails when it passes. R27's wait adopts that
  default and that start, with one departure: a premise that names a date is expected to wait until it, so the clock
  starts there when that date is later.
- **One alert per episode** (idempotent alerting, as Alertmanager groups a firing alert until it resolves). Station
  (a) files one Issue per premise episode; `_premise_wait` already records one wait per episode.
- **Reserved capacity for a named class.** Slurm's QOS and Kubernetes' PriorityClass, R40's own prior art: a class's
  reservation bounds how many of the class run, and members of the class are not each other's admission check.
- **Least privilege and fail-safe defaults** (Saltzer and Schroeder 1975). A deletion is admitted by a declaration,
  not by the absence of one; a graph that cannot be read refuses rather than admits.
- **Complete mediation** (Saltzer and Schroeder 1975). A userspace parser of shell spellings is not it; PL-018 (an
  OS-enforced read deny) is. Until then the guard says what it does not cover, as a test suite reports a known
  failure (`xfail`) instead of omitting the test.

### Internal

- AD-038 ADDENDUM 18 (R27 as amended, SEL-065) and ADDENDUM 17 (R40, R44 and R45 as amended, SEL-062): the rulings
  amended here. AD-038-R49 (`seldon.core.wildmatch`): the one matcher a `deletable` pattern is read by.
- REVIEW-001 F-06 and PL-018 (`docs/design/seldon_architectural_decisions.md`): the guard's claim is ordinary reach,
  and the complete form is deferred to a sandboxed pilot dispatch.

## 3. Rulings

- **Amends AD-038-R27: A premise line may end `| at: launch`; registration records it unevaluated (`at_launch`), and station (a) evaluates it with the task's other premises before the session starts; a launch premise whose check runs and fails is a wait, not a false premise: the launch is refused `premise_waiting` once per episode of the same premises waiting, with no Issue and no stuck streak, the premise is run again on every pass, and the task launches on the first pass where it holds; a wait that passes `dispatch.stations.premise_wait_timeout_s` (seven days unless declared), counted from the later of its episode's first record and the date the premise names, becomes a false premise (`wait_expired`) with its Issue; a check that timed out is unrunnable, never a wait; c13 releases a premise refusal only when every premise it recorded ran and failed and is a launch premise now, and while a refusal's Issue is open the same premises file no second Issue.**
  F-02 and F-03. The expired wait joins the path every false premise takes (an Issue, c13's hold until a person
  resolves it), so it rings where R6 (a) already rings. A resolved Issue whose premise still fails starts a new wait.
- **Amends AD-038-R40: A project may declare one coordination lane, `dispatch.coordination_lane: {name_pattern, slots, writes, merge_wait_s}`: a task whose graph name matches `name_pattern` goes first among eligible candidates, always runs in its own worktree under its own supervisor, takes one of `slots` reserved slots and no `max_parallel` slot, and is neither held back by an exclusive task, running or waiting, nor holds one back; its lane's `writes` are its declaration for every other hold, so it waits on a running or waiting non-exclusive task outside the lane whose declaration overlaps them and, running, holds them for tasks outside the lane; lane tasks do not hold each other, and at most `slots` run at once; while an exclusive task runs, its holder looks for a lane task at each inspection tick and launches it under the pass lease it already holds; no scheduled full gate starts while a lane session is in flight.**
  F-05. Two lane branches can still meet at the rebase. The merge is serial and refuses a write outside `writes`
  (R41), and a conflict blocks the later branch as any conflict does. A project that wants lane tasks one at a time
  declares `slots: 1`, the default.
- **Amends AD-038-R44: The session guard: the PreToolUse tool gate refuses a tool call that names a path under `dispatch.guard.deny_paths` or `dispatch.hive.secrets_dir` in any of the spellings it resolves: a file tool's path argument resolved against the call's working directory; a search tool (Grep, Glob, LS) whose root, or an absolute Glob pattern's literal prefix, is the guarded directory or a parent of it; a Bash command's words after shell quoting is removed (`shlex`), with `~` and environment variables expanded and each relative word resolved against the working directory as the command's own `cd`s change it, the text after a `--flag=`, and the raw text in the `~`, `$HOME` and `/private` spellings; a recursive program's operand (or, with none that exists, its working directory) that is the guarded directory or a parent of it; and a shell glob word that can expand to the guarded directory or a path under it, or, in a recursive program, to a parent of it; it runs before the tool gate reads the event store, and the paths ride on the hook's own command line (`--deny-path`).**
  F-04. Still a denylist of spellings, and still marked so: the parser is `# KLUDGE:` naming PL-018 in
  `controls._command_reach`. A path built in a shell variable or an interpreter's string still reaches it, and R45
  now reports those.
- **Amends AD-038-R45: Every limit the launch line sets is tried by planted requests before any launch when the limits' fingerprint is new or the last try could not run, and by `seldon dispatch controls`, which writes the state a pass reads: each guarded path by a planted `Read`, a planted `Bash cat`, a `cd` to its parent with a relative `cat`, a quote-split `cat`, a `Grep` rooted at its parent, a `grep -r` and a `find` rooted at its parent and a `cat` through a shell glob over its name, all fed to the installed hook command; the spellings the guard is known not to read (a path built in a shell variable, one built in an interpreter's string) are tried too and reported as `known_gap` in `limits_tried`, in the state and by the command, and a known gap that goes through refuses nothing; the spend ceiling by the inspector over a planted session at twice its ceiling; the fingerprint covers the launch line's hook command, the guarded paths, the spend factor and a sha256 of the code that enforces them (`controls.py`, `dispatch_stations.py`, `stations.py`); one `limits_tried` per fingerprint and outcome; a limit that lets its plant through refuses every launch (`limit_control_failed`, a standing condition in the stuck streak) until the limits change and hold; a plant the harness could not run (an `OSError` or a timeout) is untried, not failed: it refuses the pass it happens on as `limit_control_untried` and is tried again on the next.**
  F-04 and REVIEW-002 L4-2: controls that try only the spellings the guard was patched for are a tautology. A known
  gap is the guard's stated limit, so it does not refuse a launch; it is said beside `ok` instead of hidden by it.
- **AD-038-R51. `commit_governed` commits the deletion of a tracked path only when a pattern in the project's `desktop_commit.deletable` (git `wildmatch`, R49's matcher) names it; never a path under the governed roots (`docs/design/`, `cc_tasks/`, `handoffs/`, `issues/`, `ontology/`), and a `deletable` pattern that may match one refuses at load; never a gated design note; never the `source_file` of an artifact in the project's graph, and a graph it cannot read refuses the deletion.**
  F-01. The pre-commit hook's filter is unchanged: it guards every commit, the operator's own `git rm` included,
  and that deletion is the operator's authority (git keeps the bytes). The tool's admission is what this ruling
  narrows, because the tool is the Desktop session's commit path.

## 4. What this does not change

- PL-018 stays deferred, with its trigger (a sandboxed pilot dispatch filed as its own task). The `# KLUDGE:` marker
  names it, and the known-gap rows say on every try what it would close.
- R41's merge refusal of a lane branch's write outside `writes`, R49's protected paths, and the serial transcript.
  A project with no lane, no guard, no `deletable` and no launch premise behaves as before, except that a tracked
  deletion through `commit_governed` now refuses until a pattern is declared.
- factory declares no `deletable`, and its tick does not use this tool for its moves, so nothing of factory's changes.
