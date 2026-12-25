# RESULT: SEL-306, slosh-pipe is adopted by the standing dispatcher; its first launch waits only for this session to end

**Task:** cd18a38e. **Part A:** done. **Date:** 2026-12-25. ADDENDUM 01 read and followed.

Recall used: seldon:AD-034-R67, seldon:2026-12-13_SEL-248_seldon_go_and_adoption_say_when_every_pass_will_refuse_the_on_off_read_RESULT, seldon:2026-12-04_SEL-147_the_merge_gate_imports_the_branchs_own_seldon_in_every_subprocess_RESULT, seldon:2026-10-29_SEL-016_hazbrief_adopts_the_standing_dispatcher_and_hb70s_paused_work_is_committed_so_it_launches_RESULT

## In plain words

- **slosh-pipe is on.** `seldon go` there says `dispatch: on`. The job `com.brock.slosh-pipe-dispatch` runs every five
  minutes, and its first pass pushed 59 commits to GitHub.
- **Why his command wrote nothing:** it was never finished. It had been waiting at its first question in his terminal
  since 09:49 EST. It writes only after the fourth answer. It was left running, and answering it or closing the window
  now changes nothing (tried against the adopted project with two sets of answers).
- **No task has launched yet.** The first pass chose `a687bec6` and then waited, because this session may write in
  slosh-pipe. `seldon dispatch status` reads it ELIGIBLE. The launch ADDENDUM 01 asks to be quoted can only come after
  this session ends, so it is not quoted.
- **The chain's second task could not have launched, and has since been filed again.** `8334b38d` had words in brackets in
  its Touches header, `sims/output/ (ignored by git)`, which the dispatcher cannot read as a path. This session filed the
  defect and the corrected line in slosh-pipe (`b98322c8`). By 18:47Z the pass read a new chain: `a687bec6`, `62600a84`,
  `7e137228`, `5d122e2a`. The dispatcher's own reader finds the three new headers clean.
- **slosh-pipe's main is red on two tests, and the adoption did not cause it.** One passes or fails by rounding; the other lacks four
  display values. They are Issues `19bd78f8` and `b72a1823`, and the first task (`a687bec6`) has an addendum with both
  causes, because its own acceptance needs a green suite.

He has nothing to run.

## Evidence

`docs/evidence/adopt_slosh_pipe/README.md`: the reading of step 1, the commits, the gate and its time, the label, and
the first pass quoted.

The gate, timed once as it runs: 1,264 s wall, about 440 s of CPU, on a heavily loaded machine. 521 tests: 519 passed,
2 failed (the two above), and the known race (Issue 4f57beb2) left out by name with its reason beside it.

## Decided here, with grounds

- **`seldon hooks install` was run in slosh-pipe.** Without the `merge=union` lines it writes, c16 refuses every launch.
- **The project's `.venv` is declared as the interpreter** (`dispatch.stations.interpreter`). The dispatcher's own python
  lacks the solver packages. SEL-016 recorded the same gap for hazbrief and could not close it, because that `.venv`
  has no seldon; this one has.
- **`literature/pdfs` is linked into each worktree**, since the third task saves two papers there and a worktree is
  removed after its merge. Its ignore line lost the trailing slash so that the link is ignored.
- **`sims/output` is not linked.** The merge gate must build its own C kernel there. The runs task may name the
  primary's folder by path.
- **Nothing cuts the two-hour run short.** The block sets no limit on a session's length; the default time limits are on
  checks and gates.

## Not done

- No line of seldon's code changed: this branch adds two documents.
- **The first Stop gate was red on three tests, by time and not by this branch** (355 passed, 3 failed, 2,687 s). All three
  are in `tests/test_sel291_a_gate_that_fails_refuses.py` and failed `assert None == 0`: the recorder writes no exit code
  for a unit it cut off at the fixture's 60 s limit. On the same commit, run by themselves, they passed (19 passed in
  72.60 s, load average 203). The limit is left as it is and filed as Issue `beb38871`; the gate runs again on this commit.
- The two red tests were not mended here. They are slosh-pipe's own code and data.
