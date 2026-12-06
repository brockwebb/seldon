# SEL-154 steps 2 and 3: the bounded-lock test, run alone and under load, before and after the change

**Finding: the failure follows the timing, not the branch.** It fails on main's base and on SEL-145's branch, at
rates that move with the machine's load and not with the tree. The test's timer and the unstage's deadline fall at
the same moment. After the change (an event instead of the timer) the test passes 310 of 310 times on this task's
tree, 200 of them under the step-2 load.

Test: `tests/test_sel149_a_filing_leaves_no_registered_uncommitted_file.py::test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged`.

## Trees

| Label | What | Commit |
|---|---|---|
| `main` | main's base at the red (and at this task's start) | `10ab735d` |
| `b145` | SEL-145's kept branch `worktree-validated-enchanting-giraffe` | `a88a4cd5` |
| `fixed` | this task's worktree with the changed test (code under test as on main) | `10ab735d` + this change |

`main` and `b145` were exported with `git archive` into `/tmp/sel154/{main,b145}` and removed afterwards. Archives
were used rather than detached worktrees: they have no git metadata to clean up, and the test builds its own repo
under `tmp_path`.

## Conditions and commands

The harness is `repro.py` in this directory. It checkpoints one JSON line per run (`step2.jsonl`, `step3.jsonl`, both
here) and skips completed keys when re-run. Every pytest is run as
`python -m dotenv -f <primary>/.env run -- python -m pytest <target> -q -p no:cacheprovider -rfE`, with
`cwd=<tree>` and `PYTHONPATH=<tree>`.

- **alone**: `<file>::<test> -p no:randomly -x`, one process, one run at a time.
- **load**: 4 copies of the **alone** command at once, with 8 CPU-bound `while True: pass` processes beside them on a
  10-core machine. n = 4 per round.
- **file**: the whole file at `-n 4` (the gate's shape: xdist workers, Neo4j tests included), with the same 8 burners.

Run order (`chain.py`, then `chain3.py`): main alone 50, b145 alone 50, main load 13 rounds, b145 load 13 rounds,
main file 10, b145 file 10. Then fixed load 50 rounds, fixed alone 50, fixed file 10.

## Step 2: before the change

| Tree | Condition | Runs | Bounded test failed | Other failures |
|---|---|---|---|---|
| main | alone | 50 | **8** | 0 |
| b145 | alone | 50 | **15** | 0 |
| main | load | 52 | **3** | 0 |
| b145 | load | 52 | **5** | 0 |
| main | file | 10 | 0 | 0 |
| b145 | file | 10 | 0 | 0 |

**Why "alone" failed more often than "load".** During the step-2 chain the machine's 15-minute load average was about
24: other sessions' suites were running, and squiddy's suite and `kitpass record-pass` were seen in `ps` afterwards.
When the same alone runs were repeated later, with the load average at 7, they gave 0 of 20 on main and 0 of 40 on
b145 (foreground), and 0 of 40 on b145 (detached). So in this table "alone" means alone in the test, not alone on the
machine. What decides the outcome is the machine's load at that moment, not which tree is under test. Both trees fail
under both conditions, and the 8 against 15 gap between them is the same order as the run-to-run swing on a single
tree (8 of 50 against 0 of 20 on main).

**Which of SEL-145's changes moves it: none.** SEL-145 touches no file the test imports or reads (`observed.md`).

### The mechanism, traced

`trace_plugin.py` (here; driven by `trace_runs.py` and `trace_loaded.py`) timestamps every `cc._git` call from the `add`'s start.
Here is one failing run on `main`, with 14 burners beside it:

```
    add start= 0.000 end= 0.029 rc=0      <- lock written; Timer(0.8) due at ~0.829
 commit start= 0.030 end= 0.064 rc=128
 commit start= 0.189 end= 0.219 rc=128
 commit start= 0.382 end= 0.414 rc=128
 commit start= 0.440 end= 0.477 rc=128    <- commit's deadline (0.430) passed: gives up, as designed
     rm start= 0.477 end= 0.502 rc=128    <- unstage starts; its deadline is 0.877
     rm start= 0.619 end= 0.660 rc=128
     rm start= 0.839 end= 0.882 rc=128    <- lock still present at 0.882, the timer is >= 53 ms late; now >= deadline
E       assert 'A  cc_tasks/..._bounded.md\n' == '?? cc_tasks/..._bounded.md\n'
```

Here is a passing run (foreground, load average 7). Its last try lands only 94 ms after the lock's removal:

```
     rm start= 0.508 end= 0.537 rc=128
     rm start= 0.660 end= 0.710 rc=128
     rm start= 0.840 end= 0.887 rc=128    <- lock still present (timer due ~0.815)
     rm start= 0.981 end= 1.044 rc=0
```

Every `sleep` in `git_index_waiting` overshoots by about 50 to 130 ms, and so does the `Timer`. Whether the
unstage gets a try after the timer fires depends on that slack and on each git call's time. So the outcome is set by
scheduler latency, not by the code under test. This is the supposed cause in the task's failure class, now
confirmed.

## Step 3: the change and after it

The change is in the test file only. `_Planted` gains `until_failed="rm"`: the lock stays held from the `add` until the
first `git rm` (the unstage) has returned refused by it, and it is removed at that moment. Then:

- the commit surely gives up, because the lock is held through every one of its tries, whatever their timing;
- the unstage surely meets the lock once, and then finds it free on its next try (0.05 s later, inside its 0.4 s wait).

The behaviour claim and its assertions are unchanged: `sha is None`, the failure names `index.lock` and `0.4`, and the
file is `??`, never `A`. Three assertions are added: the commit tried at least twice, the lock was released by a
refused `rm`, and the unstage tried at least twice. `hold_s` stays for the reproduction tests, where the lock must be
freed while the commit still waits; their margin is 0.6 s or 1.0 s against a 30 s wait.
`test_a_filing_whose_commit_cannot_happen_leaves_nothing_registered_and_nothing_on_disk` (Neo4j) had the same shape,
`hold_s=0.8` against two 0.5 s waits, and now uses `until_failed="rm"` too. `seldon/core/filing.py`,
`seldon/commands/cc.py` and `filings.index_lock_wait_s` are untouched.

What is left of timing: the unstage's first refused try must return within the 0.4 s wait, so that its retry runs.
One git subprocess was 25 to 60 ms in every trace above, under 14 burners, which leaves 6 times the margin or more.

| Tree | Condition | Runs | Bounded test failed | Other failures |
|---|---|---|---|---|
| fixed | load | 200 (50 rounds x 4) | **0** | 0 |
| fixed | alone | 50 | 0 | 0 |
| fixed | file | 10 (whole file, `-n 4`, 8 burners) | 0 | 0 |

At the step-2 load rate before the change (8 of 104), about 15 failures would be expected in 200 runs (8 / 104 x 200); 0 were seen.

### Red proof: the changed test still catches the incident

`redproof.py` (here) ran HEAD's tree with this file's test, 5 times per variant, editing
`_commit_registered_file` in the copy only:

| Variant | Result |
|---|---|
| code as on main | pass 5/5 |
| unstage does not wait (`_git` in place of `run` for the `rm`) | **FAIL 5/5** (`the unstage waited for the index and tried again`, `count('rm') == 1`) |
| neither waits (the pre-SEL-149 shape) | **FAIL 5/5** (`the commit waited for the index before giving up`) |
