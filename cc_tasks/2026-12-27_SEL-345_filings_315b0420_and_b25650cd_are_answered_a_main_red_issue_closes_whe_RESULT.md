# RESULT: SEL-345, a main_red Issue closes when its red ends, and the cut-over says why it cannot run

**Date:** 2026-12-27. **Outcome:** done, Parts A and B.

When main goes red, seldon opens an Issue marked "DO NOW". That Issue now closes by itself when the red ends, with a note saying what
ended it. And `seldon events cut-over`, in a project with no dispatcher, refuses in one line instead of a traceback.

Recall used: seldon:AD-034-R39, seldon:AD-040-R5

**Failure class:** none (lookup of seldon/commands/dispatch_gate.py and seldon/core/event_ref.py offers no key) | seen before: first | cause: neither of the two events that end a closure wrote to its Issue, and `cut_over` loaded the dispatch block outside its own refusals (record: docs/evidence/main_red_issue_closes/open_issues.md) | change: removes the cause | sfv: unclassed

## Part A: the Issue

**A red ends in two ways, and the filing saw one.** Either a later scheduled run passes, or a branch lands on a passing full gate. Of
the 11 reds that have ended in five repositories, 5 ended by a landing. The next scheduled run finds nothing left to end, so closing
the Issue only in the passing run would have missed those five. One of them is `76e27795`, the Issue the filing asks about.

So both now close it, and every scheduled run also closes any whose closing was missed. The note names what ended the red, not the run
that noticed. A graph that cannot be written is said on stderr and changes nothing else.

**The three Issues.** All three are resolved; none was live.

- `76e27795`: ended 2026-12-14T04:28Z, when task `00a9a9e9` landed on full gate `d54dd266`.
- `8b5dd12e`: ended 2026-12-22T15:47Z, when scheduled run `42954f09` passed.
- `c3c0e31c`: ended 2026-12-26T09:50Z, when scheduled run `c19a6e88` passed.

**Other repositories** have six open, listed in `docs/evidence/main_red_issue_closes/open_issues.md`. Five have ended and close at that
repository's next scheduled run on a release that holds this. One is live: hazbrief-mcp's main has been red on the record since
2026-12-18 (`a0b95c03`).

When main is read as red, and what a closed main stops, are unchanged.

## Part B: the cut-over

**A project with no dispatcher keeps its tracked store.** The store moves because passes and parallel sessions dirty a tracked one, and
such a project has neither. AD-040's plan lists only projects that have a dispatcher today. The command and its dry run, with and
without `--back`, now refuse in one line, exit 1 and change nothing. A `dispatch:` block that does not load is refused the same way,
with its own reason.

**One consequence, recorded in the amendment to AD-040-R5:** the code for a tracked store was to stay until every listed repository had
moved. It now stays as long as a project without a dispatcher uses it. Seven do.

## Tests

- `tests/test_a_main_red_issue_closes_when_main_is_green.py` (9) and `tests/test_the_cut_over_says_why_it_cannot_run.py` (6). All 15 failed
  before the change. One runs a real dispatch whose branch lands on a full gate and closes the Issue.
- 1,182 tests in 56 files pass: these two, every test file that names the modules or commands changed, and the merge gate's own plan
  for this change. The whole suite was not run.
- `seldon verify` reports two issues, neither from this change: three documents modified since their hash was taken, and 1,331 documents
  never cataloged.

## Records

- AD-034 ADDENDUM 65 amends R39. AD-040 ADDENDUM 03 amends R5. Both register records are pending and are numbered at the merge.
- `docs/evidence/main_red_issue_closes/survey.py` prints the number to watch: open `main_red` Issues whose red has ended. Expected none in
  a repository after its next scheduled run on this release.

**Files outside Touches:** `seldon/core/gate_plan.py` (what ended each red, read in the same place as whether main is red),
`seldon/commands/dispatch_worktree.py` (one call at each of the three finishes of a landed branch), `seldon/commands/gate.py` (one
message), and `docs/design/AD-040_ADDENDUM_03_a_project_with_no_dispatcher_keeps_its_tracked_store.md`.

## For factory

**Nothing to build:** both filings are answered, and your open Issues close by themselves.

- **Who closes the Issue now:** whatever ends the red. The scheduled run that passes closes it, or the finish of the branch that lands on
  a passing full gate. Built under SEL-345.
- **`76e27795`** is resolved. A landing ended its red on 2026-12-14, about two hours after it opened.
- **Your own two,** `17493cab` and `7f0a4a4f`, are about reds that ended on 2026-12-14 and 2026-12-16. Your next scheduled run closes them,
  once your pass runs a release that holds SEL-345.
- **A project with no dispatcher keeps its tracked store,** and the cut-over and its dry run say so. icsp_notebook has a `dispatch:` block
  now, so this no longer stops it: its place in plan W2 is a cut-over job like the others.
