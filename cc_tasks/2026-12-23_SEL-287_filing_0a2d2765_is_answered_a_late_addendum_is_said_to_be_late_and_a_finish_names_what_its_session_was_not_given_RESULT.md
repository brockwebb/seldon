# RESULT: SEL-287, a late addendum is said to be late, and a finish names what its session was not given

Filing `0a2d2765` asked two questions.

1. **Can the filer learn, when filing on a running or finished task, that no session is due to read it?** Yes. The reply of `seldon cc file`
   and of `seldon_cc_file` now says so, and says what would carry the text. The addendum is filed either way.
2. **Can a finish with an unread addendum be seen from the record?** Yes. Every `dispatch_finished` now carries `addenda_not_given`, a list of
   paths. It changes no outcome: a green merge still merges.

Over the past record, the rule names all 11 addenda that were on main when their task last finished and that no session was given. It names
none that a session had read or written itself. Six more were filed after the last finish, where the reply is what answers them.

Recall used: seldon:AD-038-R26, seldon:AD-034-R21, seldon:AD-038-R58, seldon:LESSON-003, seldon:LESSON-004

**Failure class:** none (looked up: seldon/core/filing.py, a candidate group with no key; 0a2d2765, held by no class) | seen before: first | cause: `file_addendum` checks that the base task is registered and never reads whether it has launched or finished, and the finish compares nothing with the addenda its launch listed (record: seldon/core/filing.py `file_addendum`; factory docs/evidence/fac546/opened.csv) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist for this task. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What the filer is told

| The task is | The reply |
|---|---|
| Not launched yet, or put back on the queue | As before: read beside it at launch |
| Running | Its session is not due to read this one. A relaunch would, if the task stops before it merges; otherwise file a new task |
| Completed, verified, superseded, withdrawn, rejected, or merged and waiting on its return | No session is due to read it. File a new task |
| Blocked | Its next launch reads it, if there is one |
| Unreadable in the record | Whether a session will read it is not known, and why |

**A session filing on its own running task gets a different notice.** It wrote the text, so telling it that it is not due to read it would be
false. It is told that no other session is due to, and to say in its RESULT what the addendum changes.

## What the finish carries

- `addenda_not_given`: `[]` for none, or the paths. `null` with `addenda_not_given_error` means that it could not be read.
- **Given** means listed at launch, or present in the commit the worktree was cut from. The second part is needed: FAC-482's addendum missed the
  launch's list by seconds and its session did read it.
- **A session's own addendum is left out.** One its branch wrote is recorded as `merge.addenda_written`.
- **Nothing more was built for an addendum filed after the finish.** The replay found six. One was on a merged task and five on blocked tasks
  that were never launched again. In each case the filer would now be told.

## One gap found on the way, and closed

An interrupted task resumes in its old worktree, which does not hold an addendum filed since. The launch listed the addendum but the session could not
see it, so "the next launch reads it" would have been false. The resumed session's prompt now names each such addendum and the
`git show` that prints it. None of the 10 resumes on record met this.

The rulings are AD-038-R59, R60 and R61 in AD-038 ADDENDUM 32.

## Evidence

| Check | Result |
|---|---|
| Part A's test file before the change (`docs/evidence/late_addenda/red_filing.txt`) | 16 failed, 3 passed |
| The same file after | 19 passed |
| Part B's test file before the change (`docs/evidence/late_addenda/red_finish.txt`) | 13 failed |
| The same file after, with whole serial and parallel passes that merge | 13 passed |
| Replay over nine repositories (`docs/evidence/late_addenda/replay.md`) | 11 of FAC-546's 20 named, the other 9 explained |
| Serial dispatch transcript, re-recorded | equal to the old one once the new key is removed from its two finishes |
| `prior-art verify` of AD-038 with ADDENDUM 32 | pass, with the tree's code |
| 177 test files that name the dispatcher, finishes, filing, resumes or the MCP server, each in its own process, the two new files included | 3059 passed, 0 failed, 1 skipped |

The three Part A tests that passed before the change are the cases whose reply had to stay as it was. The full suite was not run here; the
merge gate selects its own tests.

**Return filed:** factory FAC-592 (`2ea9f5e3`). The filing closes when this task merges.

## Outside the task's Touches

- `seldon/commands/dispatch_worktree.py`: the merge record's `addenda_written`, and the resumed session's prompt.
- `tests/test_dispatch_serial_transcript.py` and its fixture: every finish has the new key.

## For factory

**Title:** the check-in treats an addendum that a finished task's session was never given as open work
**Edit needed:** the check-in reads `addenda_not_given` from a task's newest `dispatch_finished`
**Touches:** scripts/coordinator_tick.py, scripts/coordinator_tick.yaml

Both questions of `0a2d2765` are answered yes. They take effect in each repository once it runs a seldon release that holds SEL-287.

1. **Where to read it:** the event store, event `dispatch_finished`, `payload.addenda_not_given`. It is a list of project-relative paths. `[]`
   means none.
2. **Read only the task's newest finish.** An addendum named at an earlier one may have been read by the relaunch, as SEL-283's was.
3. **`null` or no key is not "none".** `null` comes with `addenda_not_given_error`. A finish from before the release has no key.
4. **On a merged task,** a named addendum needs a new task, or a word that it is moot. **On a blocked task,** the next launch reads it.
5. **The field does not cover** an addendum filed after the finish, or a task that ended with no `dispatch_finished` (launched by hand). `cc file`
   tells the filer in both cases. An addendum committed another way after the finish is told to nobody.

The two files under Touches are where factory appears to read finishes for the check-in. If that belongs elsewhere, factory should correct it.
