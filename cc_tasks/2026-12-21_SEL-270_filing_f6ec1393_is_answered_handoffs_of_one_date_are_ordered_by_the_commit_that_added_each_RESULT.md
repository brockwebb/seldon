# RESULT: SEL-270, filing f6ec1393 is answered: handoffs of one date are ordered by the commit that added each, not by file mtime

**Task:** `cc_tasks/2026-12-21_SEL-270_filing_f6ec1393_is_answered_handoffs_of_one_date_are_ordered_by_the_commit_that_added_each.md` (task 187f0811). **Date:** 2026-12-21.
**Answers:** seldon:f6ec1393 (factory FAC-484, via OODA-480).
**Governing:** AD-028 (the date in the name stays the first key), AD-030-R2 (read from the record).

**Failure class:** handoff_order_by_mtime | seen before: first | cause: `seldon/core/handoff.py` `handoff_files` `key` and `seldon/commands/go.py` `_handoff_sort_key` broke a tie between two handoffs of one date by `st_mtime`, which git does not keep, so the order of two same-date handoffs depended on which checkout read them | change: removes the cause (one shared `handoff_order` keys a tie by the commit that added each handoff, from one `git log` per directory; mtime only when git cannot be read, and then said) | sfv: none

Recall used: seldon:AD-028
(AD-028's `(date, …)` key, set by `b5dc3bd7`, is kept as the first key; only the tie-break changed.)

Document line: none, the order is stated in the docstrings of `handoff_order`/`handoff_sort_key` and in `docs/evidence/handoff_commit_order/README.md`; no CLAUDE.md or README line names how handoffs are ordered.

## What was done

1. Read the filing, `seldon/core/handoff.py` (`handoff_files`, `handoff_boundary`, the closeout's warnings),
   `seldon/commands/go.py` (`_handoff_sort_key`, `_find_latest_handoff`, both brief forms) and
   `tests/test_handoff_picker.py`. No ADDENDUM of this task's stem existed.
2. Tests first: `tests/test_handoffs_of_one_date_are_ordered_by_the_commit_that_added_each.py`, 15 cases on real
   temporary git repositories (A committed before B on one date, A's mtime then set later). Red kept in
   `docs/evidence/handoff_commit_order/red.txt` at `c580a6e0`: the file's collection error (the helper did not
   exist), then a behavioural red from `/tmp/sel270_red.py` against the unchanged readers: `handoff_files[0]` and
   `_find_latest_handoff` both FAIL (open A).
3. The change, in `seldon/core/handoff.py`:
   - `handoff_commit_times(directory)`: ONE `git -C handoffs log --no-renames --diff-filter=A --format=%x00%ct
     --name-only --relative -- .`, giving `{name: time of the commit that added it}` (newest addition wins for a name
     added twice; `--no-renames` counts a renamed file as added under its new name). Never raises: a missing or
     failing `git`, or a directory outside any repository, returns no times and the reason.
   - `handoff_sort_key(path, times)`: `(date in the name, uncommitted-or-not, time, name)`. A handoff not yet
     committed ranks above every committed one of its date (tier 1 vs 0); committed ones order by their adding
     commit; without a record, mtime as before. The name makes the order total.
   - `handoff_order(project_dir)` returns the files and a `problem` set only when git could not be read AND two
     handoffs share a date (the only case where mtime decides anything). `handoff_files` returns its files; the
     closeout adds the problem to its existing `warnings`.
   - `go.py`: `_handoff_sort_key` delegates to `handoff_sort_key`; `_find_latest_handoff` reads `handoff_order`, so
     the two readers cannot disagree. Both brief forms add `**⚠ handoff order:** …` under the Latest Handoff when
     the problem is set (only when the handoff was not named explicitly).
4. Factory's FCT-28 pair, read in a fresh `git worktree --detach` of factory's primary at `2d8fe38b` under `/tmp`,
   removed after; nothing written into factory (`docs/evidence/handoff_commit_order/factory_fct28.md`). Both files
   had the same mtime second in the fresh worktree. Before: `..._with_additions_waits_on_three_edits.md` (the
   superseded one) first. After: `..._draft_v2_waits_on_his_review.md` (committed 10:11:05, 108 s later) first.
5. `tests/test_handoff_picker.py`: every same-date case there (`TestSameDateSlugCannotDecide` both cases,
   `TestMixedDirectory.test_dated_undated_and_debris_together`, `TestGoContextUsesTheFixedPicker`) pins mtime as
   the tie-break. They still hold, since their fixtures have no commit adding the handoffs, so no case changed;
   only the module docstring was corrected. It said `handoffs/` is gitignored, which is false since §6.1. It now says
   these cases pin the no-record fallback and points to the new file.
6. Return: written under `## For factory` below; `seldon cc return --dry-run` checked it (see Tests). The dispatcher's
   `file_return_at_merge` files it at the merge, following SEL-232/SEL-233. This task runs in a worktree and does not
   write into factory.

## Tests

- `python -m pytest tests/test_handoffs_of_one_date_are_ordered_by_the_commit_that_added_each.py tests/test_handoff_picker.py`: 30 passed.
- With `.env` loaded: `tests/test_go.py tests/test_go_brief_listings_are_bounded.py tests/test_handoff.py
  tests/test_handoff_picker.py tests/test_handoffs_of_one_date_…py tests/test_sel178_…py tests/test_desk001_desktop_commit.py
  tests/test_session_identity.py`: 197 passed in 83 s.

## Hypothesis, predicted against actual

Predicted: with the adding commit as the tie-break, both readers open the later-committed handoff of a date in every
checkout, whatever the mtimes, with one `git` call per directory. Refuted if either reader opens the superseded one in
a fresh worktree, or if more than one `git` call is made. Actual: the later commit opens in the test repository and in
factory's fresh worktree; `TestOneGitCallPerDirectory` counts 1 call for 7 handoffs. Not refuted. The number to watch:
`**⚠ handoff order:**` lines in briefs and `seldon handoff` WARNINGs, which appear only when the order fell back to
mtime; in a git checkout it is expected to be zero.

## Departures

- `handoff_boundary` (the session-window reader) still uses mtime when it agrees with the declared date. It decides a
  window's start time, not which handoff opens a thread, and is outside this task's ask; left as found.
- A handoff with no date prefix now takes the date of its tie-break time: the adding commit when committed, else
  mtime. Before, it was always mtime. The record's time is the reason, and the picker's undated cases (no commit)
  are unchanged.
- No `git` timeout: no other seldon git helper sets one (`seldon/core/worktree.py`, `recall.py`), and
  `GIT_TERMINAL_PROMPT=0` stops the one way a local `git log` waits.
- ADDENDUM 01 (`..._ADDENDUM_01_remove_the_unused_re_import_from_go_py.md`): the merge gate was red on
  `test_sel081_no_pyflakes_message_in_the_package` because moving `_HANDOFF_DATE_PREFIX_RE` left `import re` unused in
  `seldon/commands/go.py`. This session cherry-picked `ebdbf174` onto `worktree-wild-frolicking-jellyfish` and deleted
  that import (no `re.` use remained); pyflakes is clean and the sel081, picker and SEL-270 tests pass, 48 of 48
  (`docs/evidence/handoff_commit_order/green_after_addendum_01.txt`).

## For factory

Two handoffs of one date are now ordered by the commit that added each, not by file modification time, so every
checkout and worktree opens a thread on the same handoff, the later-committed one. A handoff still being written
(not yet committed) ranks above the committed ones of its date. In a fresh worktree of factory, the 2026-12-17 FCT-28
pair now puts `..._draft_v2_waits_on_his_review.md` first, where FAC-484 saw the superseded one. If git cannot be read
and two handoffs share a date, `seldon go` says so under the Latest Handoff with `**⚠ handoff order:**`. Seldon change:
SEL-270, `seldon/core/handoff.py` `handoff_order`. Nothing is asked of factory.
