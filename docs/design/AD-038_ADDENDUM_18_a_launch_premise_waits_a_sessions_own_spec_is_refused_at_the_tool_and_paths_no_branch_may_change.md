# AD-038 ADDENDUM 18: a launch premise that does not hold yet waits, a session's edit of its own spec is refused at the tool, and a project may name paths no dispatched branch may change

**Date:** 2026-11-29. **Status:** Accepted. R47 and R48 are implemented by SEL-065
(`cc_tasks/2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered.md`).
R49 is accepted and **not built** in SEL-065, because that task builds no fix that needs a decision none held.
**Answers:** factory `009d7ff2` (a premise false only until its date holds its task forever), factory `29aca810`
item 2 (the session's own task file, refused at the tool), factory `12dc162d` (a path no dispatched branch may write,
in any lane).
**Amends:** AD-038-R27. **New:** AD-038-R48, R49.
**Code:** `seldon/core/stations.py` (`review_premises`, `WAITING`, `REFUSED_PREMISE_WAITING`, `premise_until`,
`is_wait_premise`); `seldon/core/dispatch.py` (`REFUSAL_REASONS`); `seldon/commands/dispatch.py` (`_premise_review`,
`_premise_wait`, `premise_waits`, `_premise_holds`, `dispatch status`); `seldon/commands/dispatch_stations.py`
(`premise_holds`, `tool_gate_command`); `seldon/core/controls.py` (`own_task_refusal`).
**Tests:** `tests/test_sel065_seven_filings.py`; `tests/test_sel040_addendum_files_and_launch_premises.py` (two
assertions moved from R27's reading to R47's).

## 1. Evidence

1. **SEL-061 waits on a correct premise that nothing will clear.** SEL-061 (`2098b773`) carries
   `a week has passed since SEL-060 was filed (2026-12-05 or later) | check: sh -c "test $(date +%Y%m%d) -ge 20261205" |
   at: launch`, the form R27 offers for a premise meant to hold later. Station (a) refused it `premise_false` at
   2026-11-28T01:52:39Z and filed Issue `0e13405d` ("Correct the premise (or the task) and resolve this Issue"). From
   then on c13 held the task on the open Issue without running the premise again, and the stuck streak rang after three
   passes. On 2026-12-05 the premise is true and the task would still be held: only a person resolves the Issue, and its
   text calls a correct premise wrong. Reproduced by
   `test_sel061s_premise_is_a_wait_until_its_date_not_a_false_premise` and
   `test_sel061s_issue_no_longer_holds_it_once_its_premise_reads_as_a_wait`, both red on the base tree.
2. **A spec edit is refused after the session can act.** factory FAC-61 counted five `spec_modified` merge blocks in
   30 days in two repositories (hazbrief HB-64, HB-106, HB-107, HB-232; factory FAC-55). Each was refused by the merge
   round's `_spec_modified` after its session had exited, and each was landed by a redrive, a supersede or a replay.
3. **No path is closed to every lane.** factory's bank applies an answered top-up from `for_operator/done/`. A
   build-lane branch has no write set (`seldon/core/lane.py`: `writes` binds the coordination lane only), so a branch
   that writes `for_operator/done/<item>.md` merges on green, and `done/` then holds an answer the operator never gave
   (factory REVIEW-002 F-04). factory closed the tick's half in FAC-71 and records the rest as open (its DN-004
   ADDENDUM 03).

## 2. Prior art

### External

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory.

- **A sensor waits, it does not fail.** Airflow's `BaseSensorOperator` in `mode="reschedule"` releases its worker
  slot when its condition is false and is poked again at its interval. It fails only at its `timeout`. A DAG's
  `start_date` is a time gate, not an error. cron and `at(1)` express the same thing for a date. R47 takes the split:
  a launch premise that does not hold yet is a wait. A premise with no `at:` is still a factual check (R5, AD-037-R6 a).
- **Deferred constraint checking** (SQL-92 `SET CONSTRAINTS ... DEFERRED`), R27's own prior art. A deferred
  constraint that fails at commit rolls the transaction back, and it can be retried. It does not raise a defect against
  the schema.
- **Poka-yoke at the source** (Shingo, *Zero Quality Control*, 1986). A mistake-proofing device stops the defect where
  it is made, not at final inspection. R48 applies the merge's own `spec_modified` test at the tool call.
- **Protected paths.** GitHub's CODEOWNERS and rulesets ("restrict file paths"), GitLab push rules and Gerrit's
  path-scoped access refuse a change to a named path whatever branch carries it. Their patterns follow git's
  `wildmatch` semantics (`gitignore(5)`: `*` does not cross `/`, and `**` does). R49 takes the list and the semantics.
  `fnmatch`'s `*` crosses `/`, and factory names that as a weakness of today's lane globs.

### Internal

- AD-038-R42 (SEL-054): a project premise is a standing condition. It gets one `dispatch_refused` per episode, no
  Issue, and clears itself on the first pass that holds. R47 gives a task's launch premise the same lifecycle, without
  the stuck streak, because a dated wait is expected to last.
- AD-038-R41 (SEL-054): the coordination lane's `writes` refuse a lane branch's write outside them at the merge, named
  `lane_wrote_outside`. R49 is the same refusal for every lane, from a list the project declares.
- `seldon/commands/dispatch_worktree.py` `_spec_modified`: the spec region is `cc._split_spec`'s. Findings appended
  below the spec are allowed. R48 reads the same region, so it refuses exactly what the merge refuses.

## 3. Rulings

- **Amends AD-038-R27: A premise line may end `| at: launch`; registration records it unevaluated (`at_launch`), and station (a) evaluates it with the task's other premises before the session starts; a launch premise whose check runs and fails is a wait, not a false premise: the launch is refused `premise_waiting` once per episode of the same premises waiting, with no Issue and no stuck streak, the premise is run again on every pass, and the task launches on the first pass where it holds.**
  `seldon dispatch status` shows each wait with the date its statement or command names (`premise_until`, display only).
  A launch premise that cannot run is still `premise_false` with its Issue, and a premise with no `at:` is unchanged.
  c13 does not hold a task on an Issue filed before this ruling when every false premise that Issue names is now a
  launch premise in the task file (SEL-061's `0e13405d`). No ceiling is built: a wait that never holds stays visible in
  `status`, and a dated ceiling is for a later task to add if waits are seen to linger.
- **AD-038-R48. The session's PreToolUse gate refuses an `Edit`, `Write` or `MultiEdit` call that would change the spec region of the dispatched task's own file (what the merge round's `spec_modified` hashes), and lets through a change below the spec, the RESULT and every other file.**
  The refusal says where to write instead (the RESULT, or a Findings section below the spec). The task's addenda are
  not guarded, because the merge does not refuse a change to them. A Bash write is not read: the guard is a denylist of
  spellings (AD-038-R44 as amended), and PL-018 holds the OS-enforced form.
- **AD-038-R49. A project may declare `dispatch.protected_paths`, a list of git `wildmatch` patterns (`*` does not cross `/`, `**` does), that no dispatched branch may change in any lane; the merge round refuses such a branch as `protected_path_written`, naming the paths, before any gate runs.**
  Not built here (SEL-065's rule: a fix needing a decision none held gets its ruling and is not built in the same
  task). The patterns are matched by one function for every lane. The lane's own `writes` are left on their current
  `fnmatch` reading until a task moves them deliberately, so no lane's meaning changes in passing. `seldon verify`
  should warn on a protected pattern that matches no tracked path. A follow-up task builds it, with a red test of
  factory's `for_operator/done/**` case.

## 4. What this does not change

R5 still evaluates every premise without `at:` at registration. AD-037-R6 (a) still files an Issue for a false premise.
R47 narrows what counts as false for a launch premise and changes nothing else. Issue `0e13405d` stays open until
resolved. Once this is on main it no longer holds SEL-061. Resolving it is a one-line act for whoever reads it next,
and the RESULT gives the line.
