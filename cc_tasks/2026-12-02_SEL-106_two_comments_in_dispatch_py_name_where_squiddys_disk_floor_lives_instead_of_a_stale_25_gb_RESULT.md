# RESULT: SEL-106, two comments in dispatch.py name where squiddy's disk floor lives instead of a stale 25 GB

**Task:** SEL-106. **Answers:** seldon:2026-12-01_filing_from_factory_two_dispatch_comments_name_a_25_gb_machine_wide_disk_floor_now_15 (filing `7f2f7fb3`).
**Branch:** `worktree-fancy-plotting-kernighan`, based on main at `27018a9c`. **Commit:** `b73a5b42`.
**Addenda:** none found (`ls cc_tasks/ | grep SEL-106` lists the base task only).

Recall used: squiddy:R-163, squiddy:2026-12-01_SQ-165_the_kits_default_disk_floor_goes_from_25_gb_to_15_gb_on_the_operators_word_and_what_the_floor_measures_is_reported_RESULT

- squiddy R-163 is the decision the comments now cite as the floor's owner.
- SQ-165 is the precedent the task follows: name where the value lives, not the value. The key named was checked
  live: `squiddy/squiddy/disk.yaml` line 11 is `floor_gb_default: 15`.
- MODEL-002, R-254, AD-033-R1, DI-235, R-251 and R-257 did not change the approach.

Spend: 57,244 tokens by `seldon dispatch part-complete --part A` (wall 1,740 s), against the 0.15M estimate.

## Part A

- `seldon/core/dispatch.py`, above `DISK_NEED_FACTOR_DEFAULT`: "not the machine-wide 25 GB floor" now reads "not
  squiddy's machine-wide floor (`squiddy/disk.yaml` `floor_gb_default`, squiddy R-163)".
- `seldon/core/dispatch.py`, `disk_state` docstring (c12 rationale): "the machine-wide 25 GB floor would refuse a 2 MB
  repository's launch" now reads "a fixed machine-wide floor (squiddy's lives in `squiddy/disk.yaml`
  `floor_gb_default`, squiddy R-163) would refuse a 2 MB repository's launch". The reasoning stays: c12 is not that
  floor, and a fixed floor would refuse a small repository for a reason that is not its own.
- No code changed. `DISK_NEED_FACTOR_DEFAULT`, c12 and every value are as they were. Nothing reads squiddy's floor at
  run time.

## Checks

- `grep -q floor_gb_default seldon/core/dispatch.py`: passes.
- `/opt/anaconda3/bin/python -c "import sys; sys.exit(int('25 GB' in open('seldon/core/dispatch.py').read()))"`:
  passes.
- Full suite (`python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6 -p no:randomly`), run before the
  commit: 4764 passed, 8 skipped, 1 failed in 1,339 s. The one failure was
  `tests/test_dispatch_stuck_and_journal.py::test_a_project_with_no_dispatch_block_is_left_alone`. It fails because
  the code stamp says "uncommitted changes under seldon/", the known trap for an uncommitted worktree, and the edit
  did not cause it. After commit `b73a5b42` that file was run again: 17 passed.

## For factory

**Title:** read SEL-106's answer to filing 7f2f7fb3: dispatch.py's two comments name squiddy's floor by where it lives
**Nothing to build:** the change is two comments in seldon's `seldon/core/dispatch.py`; no behaviour moved and nothing reads squiddy's floor at run time.

The filing asked whether the two comments in `seldon/core/dispatch.py` that gave "the machine-wide 25 GB floor" should
stop stating a number now that squiddy's default is 15 GB. Yes: both now name the floor by where it lives,
`squiddy/disk.yaml` `floor_gb_default` (squiddy R-163), and state no number, so they do not go stale when the default
moves again. `DISK_NEED_FACTOR_DEFAULT`, criterion c12 and every value are unchanged, so no factory file, setting or
run changes.
