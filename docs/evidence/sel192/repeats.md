# SEL-192 Part A: the git questions a pass repeats in the same state

**Date:** 2026-12-08. **Tree:** this worktree at `e2de0322` (main at registration, with SEL-184 and SEL-187 landed).
**Run:** the plan's five files, each alone, serially, `-p no:randomly`, Python 3.12, at load 5.0 to 7.7
(`data/instr_base_progress.log`). All 108 tests passed. **Tools:** `tools/` beside this file. `tools/run_files.py ...
instr` produced the run, and `tools/analyse_repeats.py` produced every number below (`data/repeats_base.md`, `.json`).

## Method

The method extends SEL-183's instruments (`docs/evidence/sel183/profile.md` section 1). Nothing was added to seldon.

- **A git shim first on `PATH`** (`tools/prof/shim/git`). It logs every git call with its full argv, cwd and every
  `GIT_*` variable, together with its exit code, an MD5 of its stdout, and its wall time around the real git. SEL-183's
  shim kept only the first four argv words, and no answer.
- **A `sitecustomize` hook** (`tools/prof/sitecustomize.py`). It wraps `subprocess.Popen` and records, for each git
  child, the seldon frames that asked and whether `_pass` or `dispatch_once` was on the stack. The two logs join on
  the child's pid.
- **A pytest plugin** (`tools/prof/sel192_prof.py`) records each test's window.

The definitions below were fixed in `analyse_repeats.py`'s docstring before any count was read:

- A **question** is (cwd, full argv, `GIT_*` env). Its **answer** is (exit code, stdout MD5).
- A **write** is any git call whose verb is not on the read list. An unknown verb counts as a write. One write ends
  the state for every repository in the test, because worktrees share refs. This is the conservative choice.
- A **repeat** is a question asked before in the same test, with no write since, that got the same answer.
- A **changed** asking is the same question with no git write since but a different answer. Here Python moved the
  state without git.
- A question fed on stdin is never a repeat. None occurred.

**Instrument limits, stated.**
- The shim adds 13.6 to 14.9 ms to each call outside its timed window (`data/shim_overhead.txt`). The instrumented
  wall therefore runs about 175 s over a plain run. The logged git seconds do not include this overhead.
- 5,120 git calls were made by the commit hooks inside a `git commit`. git puts its own exec path first on `PATH`, so
  those calls bypass the shim. They are not in any row. They fall inside writes, so no pass memory could serve them.

## Result

| file | tests | wall s | git calls | git s | reads | writes | repeats | of calls | repeat s | same-process repeats | in-pass repeats | changed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `test_dispatch_launch` | 35 | 316 | 4,069 | 130.0 | 3,650 | 419 | 2,276 | 55.9 % | 36.7 | 2,272 (36.3 s) | 2,145 (34.3 s) | 12 |
| `test_dispatch_parallel` | 15 | 369 | 4,584 | 183.1 | 4,129 | 455 | 2,045 | 44.6 % | 36.4 | 1,868 (32.8 s) | 948 (15.6 s) | 27 |
| `test_sel024_gate_record` | 24 | 131 | 1,628 | 71.1 | 1,269 | 359 | 415 | 25.5 % | 7.2 | 409 (6.9 s) | 402 (6.7 s) | 11 |
| `test_sel054_identity_and_controls` | 21 | 336 | 735 | 33.3 | 572 | 163 | 246 | 33.5 % | 4.5 | 246 (4.5 s) | 243 (4.2 s) | 4 |
| `test_sel098_kept_hold` | 13 | 197 | 1,590 | 69.6 | 1,373 | 217 | 736 | 46.3 % | 13.7 | 650 (12.0 s) | 311 (5.6 s) | 9 |
| **all five** | 108 | 1,349 | 12,606 | 487.3 | 10,993 | 1,613 | **5,718** | **45.4 %** | **98.4** | 5,445 (92.6 s) | 4,049 (66.5 s) | 63 |

- **Calls:** 12,606, against the plan's 12,965 (SEL-184 and SEL-187 have landed since, and the run differs).
- **Repeats:** 5,718, which is **45.4 %** of calls and 52.0 % of reads.
- **Seconds in repeats:** 98.4 s of git time. That is 7.3 % of the instrumented wall, and about 8.4 % of a plain wall
  once the shim's overhead is taken out.
- **Reachable by the pass's own memory:** a repeat whose two askings were in the same process, both inside a pass. There
  are 4,049 such repeats (66.5 s). The other repeats are asked by test code (1,059 common-dir askings come from
  pytest outside a pass) and by `dispatch supervise` children (401).

### The repeated questions, and the tests that reach them

| question | repeats | git s | tests reaching it | same process | in pass | asked from (top 3) |
|---|---:|---:|---:|---:|---:|---|
| `rev-parse --path-format=absolute --git-common-dir` | 3,756 | 65.9 | 61 | 3,488 | 2,482 | `worktree.git` (under `anchor`) 769; `_standing_cleared` 317; `dispatch_once` 292 |
| `-C <proj> rev-parse --show-toplevel` | 303 | 4.5 | 54 | 303 | 291 | `_declare_union` 140; `dispatch_once` 113; `evaluate_queue` 42 |
| `rev-parse --abbrev-ref HEAD` (`tree_state`) | 235 | 3.8 | 49 | 234 | 204 | `_push` 59; `_record_own_lines` 45; `_commit_shared` 39 |
| `status --porcelain -z` | 205 | 4.2 | 29 | 205 | 88 | `_tree_reading` 96; `_gate` 56; `_merge` 42 |
| `--no-optional-locks status --porcelain` (`tree_state`) | 200 | 3.5 | 47 | 200 | 170 | `_push` 59; `_commit_shared` 39; `_pass` 29 |
| `-C <proj> check-ignore -q -- seldon_events.jsonl` | 151 | 2.5 | 49 | 151 | 123 | `evaluate_queue` 121; `dispatch_status` 16; `_declare_union` 14 |
| `-C <proj> config --get core.hooksPath` | 112 | 1.7 | 52 | 112 | 112 | `dispatch_once` 112 |
| `rev-parse HEAD` | 82 | 1.2 | 30 | 82 | 77 | `_head` 79 |

The full table, by verb and the top 30 questions, is in `data/repeats_base.md`.

- **The common-dir question is 66 % of all repeats.** `config_path` resolves each state file through `worktree.anchor`.
  `anchor` asks git for the common directory every time, from `worktree_leases`, `stuck_state_path`,
  `last_pass_path`, `held_state_path`, `lock_journal_path`, `_mark` and others. A pass asks it about 11 times
  (2,718 in-pass askings over about 244 passes). `events.git_common_dir` already caches the same fact per project.
  That cache is the in-repository precedent for treating it as fixed for the life of the repository.
- **`tree_state` runs a status for callers that read only its branch.** Seven call sites read
  `tree_state(...)["branch"]` (`commands/dispatch.py:479, 654, 719, 744`, `dispatch_worktree.py:880, 2332`,
  `core/dispatch.py:2333`). This is noted here, not acted on in this task.

## Verdict on the plan's hypothesis, first half

The plan's bar was at least a third of the calls; it would have been refuted below 15 %. Part A found **45.4 %**.
**Part B is built.** The second half of the plan's hypothesis, that Part B saves at least 7 % of the five files'
time, is weighed in `prediction.md` against these seconds, before any change.
