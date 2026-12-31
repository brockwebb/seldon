# SEL-392 decision: a refused Stop round that changed nothing ends the session

**Answers:** seldon filing `de071b38` (factory DIAG-053). **Amends:** AD-034-R11, R10 and R26. **Date:** 2026-12-31.
**Grounds:** `reading.md` beside this file.

## Decision

1. **The gate compares what the session did, beside what its checks printed.** A session is let go (`no_progress`) when two refused rounds in
   a row ran the same rows with the same ends, on one commit, in a tree that was clean both times. The output comparison stays as it was.
   Either one is enough.
2. **The rows are all of them, not the failing ones alone.** A Part recorded between two rounds is progress that the tree does not show.
   The scoped gate counts by the files that failed. A red gate that names no file is still compared by what it printed.
3. **A tree with uncommitted files is not called unchanged.** The commit does not say what is in them. No round whose commit is known had any.
4. **Main's red: the session is let go, and the merge round classes the red.** The next pass gates the branch. If the red is main's, the
   block says so and AD-034-R42 re-gates it once main is repaired. REVIEW-031 went that way on 2026-12-31 with no person.
5. **So the merge round must always run that gate.** Until now a branch let go on a red scoped gate could merge on its `check:` lines
   alone, and six did. Those lines no longer count as evidence when the session's scoped gate was red. A task with no `check:` line, whose
   session failed on that gate alone, goes to the merge round too.
6. **Each round's record holds its commit** (`commit`), and the message to the session says the new rule.

## What was weighed and not taken

- **Mask pytest's counts.** It would not have ended SEL-387R: the gate's row also holds the plan's own changing words. It does nothing for a
  shuffled order.
- **Hold one test-order seed for a launch.** Luo and others (2014, section 5, as the filing read it) advise it, and it removes one cause at its
  source. It leaves random paths and new ids, and a project without the plugin refuses the option.
- **Change only the words.** True, and it leaves the session running to the cap.
- **Keep a session waiting when its red is main's.** It would hold a lane and run the gate again and again for a repair that comes from
  elsewhere. Code can wait more cheaply.

## Prediction

- **What:** no session with a clean tree is refused three times in a row on one commit with the same rows.
- **Where to read it:** `stop_gate` records of releases that hold this change: `commit`, `rows_fingerprint`, `verdict`, and `no_progress.by`,
  which is `unchanged_tree` when only the new comparison matched.
- **Refuted if** a session still ends on `block` at the CLI's cap with its last two rounds on one commit in a clean tree.
- **The harm to watch:** a session let go `by: unchanged_tree` that was still making progress outside its tree. One such session in the first ten
  is a reason to look at the rule again.
- **Before it was switched on**, the built rule was replayed over the record (`replay_rule.txt`): it lets go at round 3 the four sessions the
  reading names, and no other.

**AI use:** a Claude session made this decision. No person has reviewed it.
