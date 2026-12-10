# RESULT: DIAG-005, why the failure class `kind:stuck:dirty_tree:other` recurs with no cause stated

**What keeps producing this kind.** Nothing keeps producing it, because it is not one kind. `other` is the value
factory's lessons give a dirty path that matches none of seven patterns. The class holds 33 refusals in ten
episodes, with nine different path sets left by eight different writers in four repositories. Only two episodes
share a path (`seldon.yaml`, 2026-12-07), and those two share a cause that is on record and already fixed. The
class "recurs" each time something new writes into a primary checkout, and it has "no cause stated" because no
single cause exists to state.

Inside it there are three real conditions:

1. **A file a tool writes into a primary that no ignore rule and no reconciler class names** (four episodes: a
   hook file, a new job's log, a build's log, Finder's `.DS_Store`). None of these cleared by itself. Each lasted
   until a person acted: 8 minutes, 25 minutes, 6.9 hours, 26 minutes.
2. **A governed file read between its writer's write and its commit** (four episodes). Three cleared with the
   writer's own commit within one pass or five minutes. One lasted about 23 hours, until a Desktop session
   committed what it had left.
3. **A person's repair in the working tree** (the two `seldon.yaml` episodes). The running release could not read
   a new configuration value, every pass crashed, and the coordinator edited the file uncommitted for one pass so
   the release could be promoted. That pass refused four tasks on the edit. seldon SEL-176 removed the need.

**Sure of:** the ten episodes, their paths and how each ended; that `other` is the classifier's fallback; that the
`seldon.yaml` mechanism is on record (DIAG-004 said it was not); that what ended the `.DS_Store` episode is an
untracked line in `.git/info/exclude` in five repositories, not four; that three of nine repositories have no
tracked rule for `.DS_Store` and one of them has no rule at any layer.

**Not sure of:** who wrote the five exclude lines. No event, commit or handoff names the writer. The nearest
record is Desktop thread FCT-20, which registered a task in critical-thinking-ai 15 seconds after the last line was
written. Also not known: how the 2026-11-24 episode in factory ended, because the dirt was gone between two passes
with no commit.

**The one observation that would settle the rest:** FAC-367's replay of the 33 events keyed by path. This
diagnosis predicts nine keys, eight with one episode and one with two, and no key with three tasks in thirty days.
If that holds, the class never recurred. If some key gathers two different writers, this reading is wrong.

**SFV class:** kind:stuck:dirty_tree:other | sfv: none (a classifier's fallback read as a class; its ten episodes are untracked files with no ignore rule, writers read between write and commit, and one hand repair, all deterministic causes inside the paper's INC-006 boundary; no carried state was lost, drifted or superseded)

**Failure class:** kind:stuck:dirty_tree:other | seen before: 11 (seldon:MODEL-002, seldon:SEC-001, squiddy:SUITE-001, factory:FAC-04, factory:FAC-09, factory:FAC-73, factory:FAC-75, factory:FAC-161, seldon:SEL-164, critical-thinking-ai:CTAI-087) | cause: the class is the fallback of factory's path classifier, which gives every dirty path that matches none of seven patterns the value `other`, so it gathers ten episodes with nine different path sets from eight different writers and has no one cause; the three conditions inside it are a file a tool writes into a primary that no ignore rule or reconciler class names, a governed file read between its writer's write and its commit, and a hand's uncommitted repair of `seldon.yaml` for a configuration value the running release could not read (record: seldon docs/evidence/diag005/episodes.txt; factory scripts/lessons.py lines 206 to 210; seldon cc_tasks/2026-12-06_SEL-176 task file and its ADDENDUM 01) | change: removes the cause | sfv: none (a classifier's fallback read as a class, deterministic causes, the paper's INC-006 boundary)

Recall used: seldon:2026-12-03_DIAG-002_why_queue_not_moving_keeps_waiting_diagnosed_read_only_RESULT

How it changed the approach: DIAG-002 found that factory's count rows are not waits until checked. The count's
rows for this class were therefore laid beside the pass logs, and their `hours` turned out to be each task's wait
until launch (5.17 h, 16.40 h, 7.51 h) for dirt that lasted one pass, one pass and 26 minutes. The other seven
hits changed nothing.

The failure-class line above is in the form the register reads. Its `change` field is the form's: this diagnosis
changed nothing. Its count is the lookup's before this task filed anything.

**Date:** 2026-12-10. **Task:** `cc_tasks/2026-12-08_DIAG-005_…_diagnosed_read_only.md` and its ADDENDUM 01, both
read before starting. **Evidence:** `docs/evidence/diag005/` (`README.md` first; scripts in `tools/`, each output
beside them). An earlier launch of this task (2026-12-09T00:56Z) ended `session_failed` after two minutes and left
no work.

## What was read

- FAC-146's page and the held `systematic-debugging` text (factory `corpus/inbox/`); phases 1 to 3 were followed.
- seldon DIAG-004's RESULT and evidence, which left its conditions 4 and 5 to this task.
- factory `state/failure_classes.json`, `scripts/failure_classes.py lookup`, `scripts/lessons.py` and
  `scripts/lessons.yaml`; nine event stores for every `dispatch_stuck` event with criterion `dirty_tree` (140; 33
  classed `other`); every repository's pass log under its own name, as far back as each goes.
- seldon SEL-176's task file, ADDENDUM 01 and RESULT; SEL-174 ADDENDUM 02; `seldon/core/reconcile.py`,
  `seldon/core/project_new.py`, `seldon/core/adopt.py` and `seldon/core/tracked_dirs.py`.
- `scripts/silent_intervals.py count --days 14` in factory, re-run with its outputs aimed at `/tmp`: 2,022 rows, 64
  with reason `dirty_tree`, all `task_refused`.
- Each repository's `.gitignore` and `.git/info/exclude`, the machine's `~/.config/git/ignore`, and gitignore(5) as
  installed.

Not read: the Claude Desktop application's own store. It is not a registered repository and it holds the
operator's conversations on every subject.

## The episodes, and the "is / is not" table

Every `other` event in the stores (`episodes.txt`, `instances.txt`), with refused passes from the pass logs where
they go back far enough (`pass_log_runs_since_october.txt`).

| # | Where, when (UTC) | Dirty path | Writer | Tasks | How it ended |
|---|---|---|---|---|---|
| P1 | seldon, 10-12 13:13 | `models/models.lock.yaml`, two task files, a refresh's evidence | a Desktop session that did not commit | 1 | **by a hand**: committed the next day, `89db8281` and `13cb6976`, about 23 h later |
| P2 | seldon, 10-17 15:55 | `governed/` manifest, pin and exports | a governed build before its commit | 5 | by itself: the build's own commit `02de85f3`, 284 s later |
| P3 | squiddy, 10-22 11:48 | `.githooks/commit-msg`, untracked | `seldon hooks install` | 1 | **by a hand**: `14663740` "commit-msg hook tracked", 474 s later |
| P4 | factory, 11-14 03:33 | `decisions.md`, `docs/plan.md` | a Desktop thread between write and commit | 3 | by itself: the thread's commit `26af8aba`, one second after the pass fired |
| P5 | factory, 11-24 23:41 | `logs/plan_page.log`, untracked | a new launchd job, before the commit that ignores its log | 1 | **by a hand, unrecorded**: 6 passes, 1,528 s; gone before the pass of 00:11:31Z with no commit. The commit that ignores the log (`49e89977`) is dated 01:45Z |
| P6 | factory, 11-28 14:55 | `logs/fac40_index_build.log` | a build run in the primary from a Desktop thread | 2 | **by a hand**: 18 passes over 8,123 s naming this log, 16 of them beside the build's evidence directory; thread FCT-9 committed it at 21:47:40Z (`3197e27f`), 6.9 h after it began |
| P7 | factory, 12-02 01:49 | `bank/grants/2026-12-05.yaml` | the tick, between write and commit | 10 | by itself: the tick's commit `c6199fc9`, 22 s after the pass fired (DIAG-004 E2) |
| P8 | seldon, 12-07 02:57 | `seldon.yaml` | the coordinator's repair, uncommitted | 4 | **by the same hand**: one pass; the file was restored from HEAD |
| P9 | seldon, 12-07 06:23 | `seldon.yaml` | the same repair, second time | 4 | **by the same hand**: one pass; edited 06:19:50Z, restored 06:27:30Z |
| P10 | critical-thinking-ai, 12-08 17:59 | `.DS_Store`, `docs/.DS_Store`, untracked | macOS Finder (written 14:04Z) | 2 | **by a hand, unrecorded**: 6 passes, 1,580 s; a `.DS_Store` line in `.git/info/exclude` at 18:26:03Z |

| | Is | Is not |
|---|---|---|
| Where | the primary checkout of seldon (4 episodes), factory (4), squiddy (1), critical-thinking-ai (1) | a worktree; hazbrief-mcp, ai-readiness-kg, arnold, aacps-ai-policy, icsp_notebook (no `other` event on record) |
| What is dirty | a path no `dirty_path_classes` pattern names: nine different path sets | the same path twice, except `seldon.yaml` (P8, P9); any path the lessons already name (107 of the 140 events) |
| Clears by itself | when the writer's own commit is on its way: P2, P4, P7 (one second to 284 s) | when the file is untracked with no ignore rule and no reconciler class: P3, P5, P6, P10. None of the four cleared without a person |
| Needs a hand | every untracked file with no home (P3, P5, P6, P10); a session that wrote and did not commit (P1); the repair itself (P8, P9) | a writer that commits what it writes |
| Left a record of the repair | P1, P3, P6 (a commit); P8, P9 (a task file, SEL-176 and its ADDENDUM 01) | P5 and P10: the dirt was ended outside git and no event, commit or handoff says how |
| Recurs after its own fix | nothing on record: no path has been dirty again after the change made for it | the class's count, which rose by a different path each time |

## The conditions

**Condition 1: the class is a classifier's fallback, read as a class.** Record: factory `scripts/lessons.py`
lines 206 to 210 (`path_class` returns `other` when no pattern matches); `scripts/lessons.yaml` lines 51 to 58;
`episodes.txt` (ten episodes, nine path sets). Three things on record follow from it:

- The class's disposition (`lessons.yaml` line 264, a rule since 2026-11-29, `repos: [factory]`) is about one path,
  `logs/fac40_index_build.log`. The trigger that filed this task counted three tasks "since its lessons
  disposition": FAC-161 (the grants file), SEL-164 (`seldon.yaml`, in seldon) and CTAI-087 (`.DS_Store`, in
  critical-thinking-ai). None is the path the rule covers. That log has not been dirty since.
- The tick filed this diagnosis for the cause of a class that has no one cause.
- Since FAC-339 the register states FAC-330's cause (the grants file's race) as this class's cause, with "since
  the cause: 0 instances" (`lookup_before_filing.txt`). The next unrelated path will be counted as that cause
  returning after its fix.

It could have been caught at FAC-79 (2026-11-29), which wrote the class's first disposition from four events
with three different paths and named one. Fix: FAC-367, filed here. Decisive observation: its replay.

**Condition 2: a file a tool writes into a primary that no ignore rule and no reconciler class names** (P3, P5,
P6, P10). Record: `episodes.txt`; factory's pass log of 2026-11-24T23:41Z to 2026-11-25T00:06Z ("unreconciled:
logs/plan_page.log: not machine-written governed state (untracked)"); critical-thinking-ai store lines 4958 and
4959. The dispatcher treats any uncommitted path as someone's work in progress and refuses the whole queue. That
is by design, and for these files nobody's commit is coming. Each member got its own fix afterwards: the
reconciler's `hooks` class (AD-038-R15) for P3, an ignore line for P5, `desktop_commit.paths` for P6 (FAC-79).
P10 got a line in `.git/info/exclude`, which is the subject of ADDENDUM 01 below. It could have been caught at
seldon SEL-020 (2026-11-01), which met the same fault for `.seldon/` and made `seldon project new` write that one
tracked ignore line and no other. Fix for the member still open: SEL-212, filed here.

**Condition 3: a governed file read between its writer's write and its commit** (P1, P2, P4, P7). Record:
`episodes.txt`; DIAG-004 condition 2 for P7. Three cleared within one pass or five minutes. Fixes already in
place: AD-038-R50 (seldon SEL-069) commits a Desktop session's untracked governed write once it is quiet, and
FAC-330 puts the tick's bank write and commit under the lock. A tracked file edited in place still waits for its
writer by design. Nothing new is filed.

**Condition 4: a hand's uncommitted repair of `seldon.yaml`** (P8, P9). Record: SEL-176's task file, "Observed",
and its ADDENDUM 01 ("Cleared by hand at 06:19:50Z: the `record:` block was removed from the working file,
uncommitted, for one pass ... The file was restored from HEAD at 06:27:30Z"); SEL-174 ADDENDUM 02 line 9 for the
first occurrence; seldon's pass log, where three passes (02:42Z to 02:52Z) and two (06:13Z, 06:18Z) ended `rc=1`
with `DispatchConfigError` before each refusing pass. The fault was that a pass loaded the whole configuration
before its release step. SEL-176 (AD-037-R32) changed that; its commits on main are dated 2026-12-07T08:00Z. No pass has
printed `seldon.yaml NOT committed` since (`endings.txt`). This corrects DIAG-004, which said the mechanism was
not on record and that factory's count named the wrong ender for these rows. The count's "a Desktop thread" was
right.

**Condition 5: a repair made where no record carries it** (P5, P10). Nothing in git, the event stores or the
handoffs says how either ended. P10's was found a day later by reading file times (factory OODA-345). No fix is
filed for this: SEL-212 removes the need for the one repair of this kind still standing, and SEL-176 removed the
need for the other.

## ADDENDUM 01, answered

**1. Who wrote the exclude lines.** Not on record. What the record does show (`ds_store_by_repository.txt`,
`sweep_writer.txt`, `fct20_handoffs.txt`):

- Five repositories, not four: critical-thinking-ai 18:26:03Z, seldon :05, factory :06, squiddy :08 and
  hazbrief-mcp :12. That is nine seconds. ai-readiness-kg, icsp_notebook, arnold and aacps-ai-policy were not
  touched.
- No event in any of the five stores and no commit on any branch lies in that minute except critical-thinking-ai's
  registration of CTAI-093 at 18:26:27Z (actor `desktop`). CTAI-093's header says "Desktop thread FCT-20 ... on the
  operator's ... one-word 'OODA' of 13:24 EST". So FCT-20 was writing in that repository 24 seconds after the
  first line and two minutes after the operator's word.
- FCT-20's handoff (factory `handoffs/2026-12-09_FCT-20_…`) has no line about a dirty tree, an untracked file or
  an ignore rule. No file modified since 2026-12-08 in any of nine repositories names the sweep except this
  task's addendum, DIAG-004 and OODA-345.

FCT-20 is the likeliest writer and nothing states it. The thread's own transcript would settle it; it is not in a
registered repository and was not read.

**2. Does the exclude line remove the cause or hide it.** It hides it, on this machine, in the five repositories
it was written to. gitignore(5) says `info/exclude` is for patterns that "do not need to be shared with other
related repositories". seldon decided the same question for `.seldon/` in SEL-020: `.git/info/exclude` and the
global excludes file "do not count: no clone or dispatched worktree inherits them from the record"
(`project_new.py`, `_tracked_ignore_rule`). The state on 2026-12-10:

| Repositories | Rule for `.DS_Store` |
|---|---|
| seldon, squiddy, hazbrief-mcp, ai-readiness-kg, icsp_notebook, arnold | a tracked `.gitignore` line |
| critical-thinking-ai, factory | only the untracked exclude line of 2026-12-08 |
| aacps-ai-policy | none at any layer; one Finder visit refuses its whole queue |

The machine's `~/.config/git/ignore` does not name the file and `core.excludesFile` is unset.

**The durable form recommended:** a `.DS_Store` rule in each registered repository's tracked `.gitignore`,
written by seldon's `seldon project new` ignore step, the step that already writes `.seldon/` there. seldon owns
it (SEL-212). The three repositories that lack the rule get it by re-running `seldon project new <path>` in each
once SEL-212's release is promoted; SEL-212's RESULT carries that list for factory. The reconciler is not taught
the file's name, for the reason `tracked_dirs.py` gives: whether a path is ignored is git's decision, and a
second list in code would leave `git status` and every other reader of the tree disagreeing with the dispatcher.

## Hypotheses, one at a time

| Hypothesis | Decisive observation | Reading |
|---|---|---|
| H1: the class has one cause | group the 33 events by path and writer | refuted: nine path sets, eight writers |
| H2: `other` is the classifier's fallback, not a named class | the function, and each event's first path against the seven patterns | confirmed: `lessons.py` lines 206 to 210 |
| H3: a release promotion dirties `seldon.yaml` (DIAG-004's open H5) | the passes before each refusing pass, and the record of that hour | refuted: the old release crashed on the new value, and a hand edited the file for one pass (SEL-176 ADDENDUM 01) |
| H4: what ended P10 is durable | which layer hides `.DS_Store` in each repository | refuted: an untracked line; three repositories have no tracked rule |
| H5: the writer of the exclude lines is on record | every event, commit and handoff of that minute | not settled: none names it; FCT-20 is the nearest |
| H6: the episodes that need a hand share a kind of dirt | each episode's ending beside whether its path was tracked | confirmed over ten: all four untracked files with no home needed a hand; the three writers that commit their own writes cleared alone; the one session that did not commit (P1) needed a hand |
| H7: keyed by path, no key recurs | FAC-367's replay | predicted, not yet run: nine keys, one with two episodes |

## The fix recommended for each condition

- Condition 1: FAC-367, filed in factory. A dirty path no pattern names is keyed by its path in the lessons, the
  register and the watch, and the class's existing disposition and cause are carried to the keys of the paths
  they name.
- Condition 2: SEL-212, filed in seldon, for `.DS_Store`. The earlier members are already fixed.
- Condition 3: nothing new. AD-038-R50 and FAC-330 are in place.
- Condition 4: nothing new. SEL-176 is on main.
- Condition 5: nothing filed. The two fixes above remove the repairs that went unrecorded.

## Fixes already filed by others

- seldon: cc_tasks/2026-12-06_SEL-176_a_configuration_value_the_running_release_cannot_read_does_not_stop_the_dispatcher_from_promoting_the_release_that_can.md
- factory: cc_tasks/2026-12-09_FAC-330_the_tick_writes_and_commits_the_grants_and_its_own_for_operator_items.md
- factory: cc_tasks/2026-11-29_FAC-79_the_four_lessons_ooda055_decided_get_their_dispositions_and_the_ooda_template_names_its_lane.md

## Filed

- seldon: cc_tasks/2026-12-10_SEL-212_seldon_project_new_writes_a_tracked_ignore_rule_for_ds_store_as_it_doe.md
- factory: cc_tasks/2026-12-10_FAC-367_a_dirty_path_no_pattern_names_is_keyed_by_its_path_so_unrelated_writer.md

## About the two filed

Each was linted in memory with factory's `touches_lint.findings` and `failure_classes.parse_line` before filing
(no findings; each line parses with a record). SEL-212 is task `23bdc25e` (estimate 0.3M) and FAC-367 is task
`c156d793` (estimate 0.5M); both are under the per-task ceiling of 1.8M. Each carries its hypothesis, what would
refute it and the number to read afterwards. Both take this class's key, because the lookup still answers with it;
FAC-367 step 5 carries such lines to the path's own key. Prior art for FAC-367 (failure bucketing, fingerprint
grouping) is named from memory and marked "requires verification": this task's `Network: none` allowed no search,
and FAC-367's first step is that read. A third filing was available and not used.

## Checks

Run on 2026-12-10 at 02:10Z from the worktree, with the evidence and this file committed:

- `sh -c "ls cc_tasks/*DIAG-005_*_RESULT.md"`: exit 0.
- `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
  exit 0. The branch changes only `docs/evidence/diag005/` (24 files) and this file.
- `coordinator_tick.py verify-diag … --home seldon --root /Users/brock/GitHub/factory`: exit 0, "2 new task(s): OK"
  (SEL-212 at 300k, FAC-367 at 500k; SEL-176, FAC-330 and FAC-79 "filed by another session: not counted"), and
  "1 cc_tasks/ file(s) changed: OK" (this file).

No test suite was run: the branch holds no code. Neither fix has been built, so neither hypothesis has been tested;
each task's replay is its first test.

## Spend

300,240 tokens at Part A's `part_complete` record (wall 1,162 s) against an estimate of 450k: 67 percent. The
earlier launch ended `session_failed` after two minutes with no RESULT.
