# RESULT: SEL-212, `seldon project new` writes a tracked ignore rule for `.DS_Store`, as it does for `.seldon/`

**Done.** `project_new.ignore_step` now keeps a list of lines, `TRACKED_IGNORE_LINES`, in the project's tracked
`.gitignore`. Each line carries its probes and its comment, and the list is `.seldon/` (SEL-020) and `.DS_Store`
(this task). A line is appended with its comment only when no tracked `.gitignore` rule covers every one of its
probes. `.DS_Store` is probed at the root and at `docs/.DS_Store`, since Finder writes it at any depth. A rule that
lives only in `.git/info/exclude` does not count, which is SEL-020's rule. A project that already has a tracked rule
in any form is left byte for byte as it was. Nothing else changed: not the reconciler, not c7, not any dispatcher
code, and no git configuration.

The replay held in 4 of 4 throwaway clones (`docs/evidence/project_new_os_file/replay.md`). Three registered
repositories still lack the tracked rule. The command that adds it in each is in "For factory" below.

**Date:** 2026-12-09 (the session's clock; the task is dated 2026-12-10). **Task:**
`cc_tasks/2026-12-10_SEL-212_seldon_project_new_writes_a_tracked_ignore_rule_for_ds_store_as_it_doe.md`. No
addenda.
**Recall used:** none. The hits (SEL-208, DIAG-005, SEL-020, AD-038-R1, MODEL-002, SEC-001, SUITE-001, AD-036-R16)
were read by title and reason. The method came from the task file, DIAG-005's RESULT (condition 2) and
`docs/evidence/diag005/`, which are on main, and SEL-020's step and tests.
**Spend:** 85,045 tokens at `part_complete` Part A (est. 0.3M), wall 341.8 s.

**Failure class:** kind:stuck:dirty_tree:other | seen before: 11 (seldon:MODEL-002, seldon:SEC-001, squiddy:SUITE-001, factory:FAC-04, factory:FAC-09, factory:FAC-73, factory:FAC-75, factory:FAC-161, seldon:SEL-164, critical-thinking-ai:CTAI-087) | cause: no tracked rule ignores `.DS_Store` in three registered repositories, two of them made by `seldon project new`, whose ignore step wrote `.seldon/` and nothing for the file macOS Finder leaves in any folder it opens (record: seldon docs/evidence/diag005/ds_store_by_repository.txt; critical-thinking-ai event store lines 4958 and 4959; seldon docs/evidence/diag005/episodes.txt P10) | change: removes the cause | sfv: none (an untracked file with no ignore rule, a deterministic cause, the paper's INC-006 boundary)

## Part A

1. **The test first.** `tests/test_project_new_ignores_the_os_file.py` has four tests:
   (a) a `.gitignore` without the rule gains it, `git check-ignore -v --no-index` names `.gitignore` for both
   `.DS_Store` and `docs/.DS_Store`, and a second run writes nothing;
   (b) a rule that is only in `.git/info/exclude` still gains the tracked line;
   (c) three tracked forms (`**/.DS_Store`, `.DS_Store`, `*.DS_Store`) are left byte for byte;
   (d) with both files planted, `reconcile.classify` lists them before the step, and lists nothing after the step's
   one-file change is committed.
   On main: 3 red, 1 green. (c) is green on main because main writes nothing for `.DS_Store`. This is recorded in
   `docs/evidence/project_new_os_file/hypothesis.md`, which was written before the change.
2. **The change** (`seldon/core/project_new.py`). `OS_FILE_LINE` and `OS_FILE_COMMENT` sit beside
   `SESSION_STATE_LINE`. Their comment names DIAG-005 P10 and SEL-212, and says that no other operating-system file
   is on record as having refused a queue. `TRACKED_IGNORE_LINES` holds both entries. `ignore_step` appends each
   missing line with its comment and reports `.gitignore + <lines>`. When nothing is missing it reports
   `.seldon/, .DS_Store ignored`.
   One existing test was restated: `tests/test_sel020_project_new_state_and_commit_paths.py::
   test_the_ignore_step_accepts_a_tracked_rule_written_another_way`. It pinned "`ok` and unchanged" for a
   `.gitignore` of `.seldon\n`, and that would now gain `.DS_Store` by design. The claim it carries is that
   `.seldon/` written another way gains no second line, and that claim is kept: the test now asserts it alongside
   the fully covered case.
3. **The replay** (`docs/evidence/project_new_os_file/tools/replay.py` → `replay.md`). Each primary was cloned
   with `git clone --no-hardlinks` into a temporary directory. The originals were only read.

   | Clone | Predicted | Actual | Unreconciled before → after | Files changed | Holds |
   |---|---|---|---|---|---|
   | critical-thinking-ai | changed | changed, `.gitignore + .DS_Store` | 2 → 0 | `.gitignore` (1 comment + 1 rule) | yes |
   | factory | changed | changed, `.gitignore + .DS_Store` | 2 → 0 | `.gitignore` (1 comment + 1 rule) | yes |
   | aacps-ai-policy | changed | changed, `.gitignore + .DS_Store` | 2 → 0 | `.gitignore` (1 comment + 1 rule) | yes |
   | seldon | ok | ok, nothing written | 0 → 0 (tracked `**/.DS_Store`) | none | yes |

   The hypothesis holds, and nothing refuted it: no planted path was still listed, no other file changed, and no
   line was appended where a tracked rule already applied.
4. **For factory.** See the section below.
5. **The numbers that show it worked.**
   - Registered repositories with no tracked rule for `.DS_Store`: **3 of 9** today
     (`docs/evidence/project_new_os_file/ds_store_at_result.txt`, from
     `/opt/anaconda3/bin/python docs/evidence/diag005/tools/ds_store.py`, the same as DIAG-005's 2026-12-10
     reading). The target is 0 once factory has re-run the command in each; to check, re-run the same script.
   - `dispatch_stuck` events with criterion `dirty_tree` whose dirty path's last component is `.DS_Store`: 2 on
     record (critical-thinking-ai store lines 4958 and 4959, DIAG-005 `instances.txt`). The target is 0 from now on;
     to check, run `docs/evidence/diag005/tools/instances.py`. It was not re-run here, because it reads factory's
     register and this change cannot have moved it yet.
   - No stop, alert, hold or check-in was added.

## Checks

- `python -m pytest tests/test_project_new_ignores_the_os_file.py -q -p no:cacheprovider`: 4 passed.
- `test -f docs/evidence/project_new_os_file/replay.md`: present.
- The tests this change touches, run with `.env`: `tests/test_project_new_ignores_the_os_file.py`,
  `test_sel020_project_new_state_and_commit_paths.py`, `test_sel019_project_new.py`,
  `test_sel057_project_new_worktree_prior_art_projections.py` and `test_sel096_event_ref.py`. 74 passed in 92.5 s,
  with no skips.
- `seldon dispatch part-complete --part A`: recorded (`23bdc25e`). Its checks ran in this worktree.

## For factory

*For factory (AD-036-R16).* On 2026-12-09, three registered repositories have no tracked `.gitignore` rule for
`.DS_Store` (`ds_store_at_result.txt`):

| Repository | What hides `.DS_Store` today | The line that adds the tracked rule, once this release is promoted |
|---|---|---|
| critical-thinking-ai | only `.git/info/exclude` line 7 (untracked, written 2026-12-08T18:26:03Z by an unrecorded hand) | `seldon project new /Users/brock/GitHub/critical-thinking-ai` |
| factory | only `.git/info/exclude` line 8 (same) | `seldon project new /Users/brock/GitHub/factory` |
| aacps-ai-policy | nothing at any layer | `seldon project new /Users/brock/GitHub/aacps-ai-policy` |

In each repository, `project new` appends one comment and `.DS_Store` to `.gitignore` and commits it with the
run's other writes, as SEL-020 did for `.seldon/`. The commit includes `.gitignore` only if it was clean before the
run. If it was dirty, the step reports `left uncommitted, dirty before this run: .gitignore` and the repository's
owner commits the file. The `.git/info/exclude` lines can stay. They do no harm once the tracked rule exists, and
this task did not remove them.

This session wrote nothing in any other repository and ran `project new` against no real primary.

## What happens next

- factory runs the three lines above after the release with this change is promoted, then re-runs `ds_store.py`
  (expected: 0 of 9 without a tracked rule).
- A new project made by `seldon project new` has the rule from its first commit.
