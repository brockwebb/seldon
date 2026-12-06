# SEL-156: the replay check's no-leftover test counts only its own process's scratch databases

Date: 2026-12-06. Worktree branch `worktree-melodic-launching-fairy`, Neo4j from the primary checkout's `.env`,
`PYTHONPATH=$(pwd -P)` so the worktree's code answers.

Change: `tests/test_replay_check.py` gains `_own_scratch_leftovers(driver)`, which keeps a scratch database only when
`SCRATCH_RE`'s pid group equals `os.getpid()` (the module's own pattern; no second one). The product module
`seldon/core/replay_check.py` is unchanged.

## 1. Red first: a foreign scratch database fails the old assertion

The new test `test_no_leftover_check_ignores_another_process_scratch_database` plants
`scratch_database_name(pid=os.getppid())` (a live pid that is not this process, so the replay's sweep leaves it, as it
would a concurrent run's), runs `replay_check`, and asserts no leftover. With the helper still listing every
`is_scratch_database` name (the old assertion):

```
python -m pytest tests/test_replay_check.py -q -p no:randomly -k "no_leftover or leaves_no_scratch"
E           AssertionError: assert ['seldon-repl...770-0948bfeb'] == []
E             Left contains one more item: 'seldon-replaycheck-p57770-0948bfeb'
FAILED tests/test_replay_check.py::test_no_leftover_check_ignores_another_process_scratch_database
1 failed, 1 passed, 44 deselected in 6.40s
```

This is the failure SEL-136 and SEL-142 saw (`seldon-replaycheck-p94944-9957ada4`), produced on purpose. The planted
database is dropped in the test's `finally`.

## 2. Narrowed: passes with the foreign database present, still catches this process's leak

`test_no_leftover_check_still_catches_this_process_leak` replaces `drop_scratch_database` in the module with a recorder
(the simulated skipped drop), runs `replay_check`, and asserts the narrowed check returns exactly the leaked name; its
`finally` drops what it leaked.

```
python -m pytest tests/test_replay_check.py -q -p no:randomly -k "no_leftover or leaves_no_scratch"
3 passed, 44 deselected in 8.54s
```

## 3. Two concurrent runs of the whole file

Two `python -m pytest tests/test_replay_check.py -q` processes started together against the same server, so each
one's replays put scratch databases on the server while the other checks for leftovers:

```
/tmp/sel156_conc_1.txt: 47 passed in 17.98s
/tmp/sel156_conc_2.txt: 47 passed in 17.61s
```

`python -m pyflakes tests/test_replay_check.py`: clean.
