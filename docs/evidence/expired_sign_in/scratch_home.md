# SEL-286 Part B: nothing to change, because SEL-283 is not on main

Read 2026-12-23 at `aab37aa6`, which is both this branch's base and main's tip.

- `git show main:tests/conftest.py | grep -n scratch` prints nothing: main has no `_isolated_scratch_home`.
- SEL-283's work is on `worktree-twinkling-leaping-adleman` (`92f92759`), unmerged. Its ADDENDUM 01, "each test gets
  its own scratch home", is on main (`1e51119a`) and asks SEL-283's own session for this fix.

So `tests/conftest.py` is unchanged and `tests/test_each_test_has_its_own_scratch_home.py` is not written.
