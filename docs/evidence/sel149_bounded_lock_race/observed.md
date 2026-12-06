# SEL-154 step 1: what was read

Task: `cc_tasks/2026-12-06_SEL-154_sel_149_s_bounded_lock_test_is_reproduced_alone_on_main_and_on_sel_145.md` (no
addenda). Read 2026-12-05.

## SEL-145 (`a5e1a91c`), kept branch `worktree-validated-enchanting-giraffe` (tip `a88a4cd5`)

- Task file `cc_tasks/2026-12-04_SEL-145_dispatch_regate_reports_a_merge_that_changed_seldons_own_code_and_every_own_code_merge_route_is_tested.md`:
  REVIEW-013 F-01. `dispatch regate` caught `OwnCodeMerged`, then fell through to `(rec,) = out` with `out` unassigned.
  Touches `seldon/commands/dispatch.py`, its own new test, and the review record.
- RESULT on the branch: the finding held and was fixed. `OwnCodeMerged` is now a `BaseException`, and
  `_own_code_recorded` commits the store's lines under the pass lease. A later commit (`a88a4cd5`) stamps SEL-127's
  retention test builds a minute apart, which fixed a one-second `built_at` tie (the Stop gate's red, 5/10 failing
  before and 0/10 after).
- `git diff --stat main...worktree-validated-enchanting-giraffe` lists 5 files:
  its RESULT, `docs/reviews/2026-12-04_REVIEW-013_…/review.md`, `seldon/commands/dispatch.py`,
  `tests/test_sel127_release_pass.py` and `tests/test_sel145_own_code_merged_routes.py`. It does not touch
  `seldon/commands/cc.py`, `seldon/core/filing.py` or `tests/test_sel149_*`.

## The red gate

`logs/dispatch/2026-12-04_SEL-145_dispatch_regate_reports_a_merge_that_changed_seldons_own_code_and_every_own_code_merge_route_is_tested.gate.log`
(primary checkout; lines 82 to 112):

```
_ test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged _
[gw1] darwin -- Python 3.12.4 /opt/anaconda3/bin/python
...
        planted = _Planted(monkeypatch, CC, "_git", repo, rel, hold_s=0.8)
        try:
            sha, failure = CC._commit_registered_file(repo, rel, "a" * 36, "bounded", wait_s=0.4)
...
>       assert _status(repo) == f"?? {rel}\n", "untracked, not `A`"
E       assert 'A  cc_tasks/..._bounded.md\n' == '?? cc_tasks/..._bounded.md\n'
tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py:124: AssertionError
FAILED tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py::test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged
1 failed, 5443 passed, 8 skipped in 2463.12s (0:41:03)
EXIT=1
```

The assertions above it passed: `sha is None`, and the failure names `index.lock` and `0.4`. So the commit gave up
past its bound as designed. The unstage then also gave up with the lock still held, which left the file staged.

## The code under test (read, not changed)

- `seldon/commands/cc.py` `_commit_registered_file`: `add`, then `commit -- <rel>`, then on failure
  `rm --cached -- <rel>`. Each goes through `F.git_index_waiting(..., wait_s=wait)`.
- `seldon/core/filing.py` `git_index_waiting`: it runs the command, and while the result is an `index.lock` refusal
  and `now < deadline`, it sleeps `min(delay, deadline - now)` and tries again. The delay starts at
  `INDEX_LOCK_FIRST_DELAY_S` (0.05) and doubles up to `INDEX_LOCK_MAX_DELAY_S` (1.0). It returns the first result
  that is not a lock refusal, or the first one read at or past the deadline.
- The test's `_Planted` writes `<git dir>/index.lock` when the `add` returns, and a `threading.Timer(0.8)` removes it.
  The commit waits 0.4 s and the unstage another 0.4 s. So the unstage's deadline falls near add + 0.8 s plus the git
  call times, the same moment the timer is due.
