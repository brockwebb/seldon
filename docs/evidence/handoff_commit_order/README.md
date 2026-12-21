# SEL-270 evidence: handoffs of one date ordered by the commit that added each

- **Observation and source.** Factory FAC-484 (factory `cc_tasks/2026-12-19_FAC-484_..._RESULT.md`, "Seen in passing")
  saw `seldon go` open on the superseded of two FCT-28 handoffs of 2026-12-17 in a dispatched worktree; filed as
  seldon `cc_tasks/2026-12-20_filing_from_factory_two_handoffs_of_one_date_are_ordered_by_file_mtime_which_a_checkout_sets.md`
  (f6ec1393). Seen once (first of its class); deterministic code, so one reproduction is the whole fault.
- **Cause.** `seldon/core/handoff.py` `handoff_files.key` and `seldon/commands/go.py` `_handoff_sort_key` broke a
  same-date tie by `st_mtime` (key set by `b5dc3bd7`, AD-028). Git keeps no mtime (Git FAQ, "Why isn't Git preserving
  modification time on files?", git-scm.com/docs/gitfaq; held copy: none, requires verification against that page);
  the record's time for a committed file is the commit that added it.
- **Hypothesis, with refutation.** Keying the tie by the adding commit's time makes the order the same in every
  checkout. Refuted if, in a fresh worktree where the superseded handoff has the later (or equal) mtime, either reader
  still opens on it, or if the change needs more than one `git` call per directory.
- **Experiment.** `red.txt`: the new test file at `c580a6e0` (collection error: the helper did not exist), then
  `/tmp/sel270_red.py` against the unchanged readers on a temporary repository (A committed before B, A's mtime later):
  both readers FAIL (open A). After the change: 15 new tests and the 15 picker tests pass; 197 across the handoff and
  go suites. `factory_fct28.md`: in a fresh `/tmp` worktree of factory, before opens the superseded handoff, after the
  later one. Predicted: later commit first in both readers, one git call. Actual: the same
  (`TestOneGitCallPerDirectory`).
- **Decision governing the change.** AD-028 (date in the name stays the first key) and AD-030-R2 (read from the
  record). No new decision: the tie-break follows the record.
- **Monitoring.** The fallback is a sensor, not a stop: when git cannot be read and two handoffs share a date, `seldon
  go` prints `**⚠ handoff order:** ...` under the Latest Handoff and `seldon handoff` adds a WARNING. Those lines are
  the series; zero of them in a git checkout is the expected value.
