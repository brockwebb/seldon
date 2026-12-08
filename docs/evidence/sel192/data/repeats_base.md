| file | tests | wall s | git calls | git s | reads | writes | repeats | of calls | repeat s | same-process repeats | in-pass repeats | changed (no git write) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test_dispatch_launch | 35 | 316 | 4069 | 130.0 | 3650 | 419 | 2276 | 55.9 % | 36.7 | 2272 (36.3 s) | 2145 (34.3 s) | 12 |
| test_dispatch_parallel | 15 | 369 | 4584 | 183.1 | 4129 | 455 | 2045 | 44.6 % | 36.4 | 1868 (32.8 s) | 948 (15.6 s) | 27 |
| test_sel024_gate_record | 24 | 131 | 1628 | 71.1 | 1269 | 359 | 415 | 25.5 % | 7.2 | 409 (6.9 s) | 402 (6.7 s) | 11 |
| test_sel054_identity_and_controls | 21 | 336 | 735 | 33.3 | 572 | 163 | 246 | 33.5 % | 4.5 | 246 (4.5 s) | 243 (4.2 s) | 4 |
| test_sel098_kept_hold | 13 | 197 | 1590 | 69.6 | 1373 | 217 | 736 | 46.3 % | 13.7 | 650 (12.0 s) | 311 (5.6 s) | 9 |
| **all five** | 108 | 1349 | 12606 | 487.3 | 10993 | 1613 | 5718 | 45.4 % | 98.4 | 5445 (92.6 s) | 4049 (66.5 s) | 63 |

stdin-fed reads (never counted as repeats): 0; first askings: 5212; git calls made inside hooks, outside the shim (untimed, not in any row): 5120
repeats share of calls: 45.4 %; of reads: 52.0 %; repeat seconds share of the files' wall: 7.3 %; in-pass same-process repeat seconds share of wall: 4.9 %

## By verb

| verb | first | repeat | changed | write | stdin |
|---|---:|---:|---:|---:|---:|
| `rev-parse` | 1851 | 4480 | 22 | 0 | 0 |
| `config` | 952 | 222 | 0 | 408 | 0 |
| `status` | 729 | 492 | 41 | 0 | 0 |
| `check-ignore` | 310 | 178 | 0 | 0 | 0 |
| `commit` | 0 | 0 | 0 | 355 | 0 |
| `add` | 0 | 0 | 0 | 353 | 0 |
| `show` | 305 | 16 | 0 | 0 | 0 |
| `ls-files` | 195 | 124 | 0 | 0 | 0 |
| `check-attr` | 242 | 58 | 0 | 0 | 0 |
| `worktree` | 132 | 22 | 0 | 114 | 0 |
| `merge-base` | 140 | 36 | 0 | 0 | 0 |
| `diff` | 132 | 36 | 0 | 0 | 0 |
| `push` | 0 | 0 | 0 | 157 | 0 |
| `rev-list` | 118 | 24 | 0 | 0 | 0 |
| `init` | 0 | 0 | 0 | 105 | 0 |
| `ls-tree` | 65 | 27 | 0 | 0 | 0 |
| `rebase` | 0 | 0 | 0 | 44 | 0 |
| `cat-file` | 33 | 2 | 0 | 0 | 0 |
| `merge` | 0 | 0 | 0 | 33 | 0 |
| `remote` | 0 | 0 | 0 | 29 | 0 |
| `checkout` | 0 | 0 | 0 | 14 | 0 |
| `log` | 7 | 1 | 0 | 0 | 0 |
| `branch` | 1 | 0 | 0 | 1 | 0 |

## The repeated questions, most repeated first (top 30)

| question | repeats | s | tests reaching it | same process | in pass | asked from (top 3) |
|---|---:|---:|---:|---:|---:|---|
| `rev-parse --path-format=absolute --git-common-dir` | 3756 | 65.9 | 61 | 3488 | 2482 | `core/worktree.py:git` 769; `commands/dispatch.py:_standing_cleared` 317; `commands/dispatch.py:dispatch_once` 292 |
| `-C <tmp>/proj rev-parse --show-toplevel` | 303 | 4.5 | 54 | 303 | 291 | `commands/dispatch.py:_declare_union` 140; `commands/dispatch.py:dispatch_once` 113; `commands/dispatch.py:evaluate_queue` 42 |
| `rev-parse --abbrev-ref HEAD` | 235 | 3.8 | 49 | 234 | 204 | `commands/dispatch.py:_push` 59; `commands/dispatch.py:_record_own_lines` 45; `commands/dispatch_worktree.py:_commit_shared` 39 |
| `status --porcelain -z` | 205 | 4.2 | 29 | 205 | 88 | `commands/dispatch_worktree.py:_tree_reading` 96; `commands/dispatch_worktree.py:_gate` 56; `commands/dispatch_worktree.py:_merge` 42 |
| `--no-optional-locks status --porcelain` | 200 | 3.5 | 47 | 200 | 170 | `commands/dispatch.py:_push` 59; `commands/dispatch_worktree.py:_commit_shared` 39; `commands/dispatch.py:_pass` 29 |
| `-C <tmp>/proj check-ignore -q -- seldon_events.jsonl` | 151 | 2.5 | 49 | 151 | 123 | `commands/dispatch.py:evaluate_queue` 121; `commands/dispatch.py:dispatch_status` 16; `commands/dispatch.py:_declare_union` 14 |
| `-C <tmp>/proj config --get core.hooksPath` | 112 | 1.7 | 52 | 112 | 112 | `commands/dispatch.py:dispatch_once` 112 |
| `rev-parse HEAD` | 82 | 1.2 | 30 | 82 | 77 | `commands/dispatch.py:_head` 79; `(no seldon frame)` 3 |
| `--no-optional-locks status --porcelain -z --untracked-files=all` | 44 | 0.7 | 16 | 44 | 41 | `commands/dispatch.py:_reconcile` 14; `commands/dispatch.py:_written_after` 14; `commands/dispatch.py:_record_own_lines` 8 |
| `ls-files --error-unmatch cc_tasks/t1.md` | 37 | 0.5 | 13 | 37 | 34 | `commands/dispatch.py:evaluate_queue` 37 |
| `rev-parse --verify --quiet HEAD^{commit}` | 34 | 0.6 | 26 | 34 | 14 | `commands/dispatch_worktree.py:_gate` 30; `commands/dispatch_worktree.py:_merge` 2; `commands/dispatch_worktree.py:_ensure_record` 2 |
| `status --porcelain --ignored` | 30 | 0.5 | 24 | 30 | 14 | `commands/dispatch_worktree.py:sweep` 30 |
| `merge-base HEAD <sha>` | 28 | 0.5 | 19 | 28 | 12 | `commands/dispatch_worktree.py:_gate` 22; `commands/dispatch_worktree.py:_merge` 6 |
| `diff --name-only --no-renames <sha> HEAD` | 27 | 0.5 | 18 | 27 | 11 | `commands/dispatch_worktree.py:_gate` 22; `commands/dispatch_worktree.py:_merge` 5 |
| `check-ignore -q -- .claude/worktrees/cli-named` | 27 | 0.4 | 15 | 27 | 25 | `commands/dispatch.py:evaluate_queue` 27 |
| `ls-tree -r -l -z main` | 27 | 0.6 | 15 | 27 | 25 | `commands/dispatch.py:evaluate_queue` 27 |
| `rev-list --count @{u}..HEAD` | 24 | 0.3 | 9 | 24 | 24 | `commands/dispatch.py:_push` 24 |
| `rev-parse HEAD^{tree}` | 22 | 0.4 | 18 | 22 | 11 | `commands/dispatch_worktree.py:_gate` 22 |
| `-C <tmp>/proj config --show-scope --get core.hooksPath` | 22 | 0.3 | 7 | 22 | 22 | `commands/dispatch.py:dispatch_once` 22 |
| `-C <tmp>/proj config --get seldon.python` | 22 | 0.3 | 7 | 22 | 22 | `commands/dispatch.py:dispatch_once` 22 |
| `-C <tmp>/proj rev-parse --git-path hooks` | 22 | 0.3 | 7 | 22 | 22 | `commands/dispatch.py:dispatch_once` 22 |
| `-C <tmp>/proj config --get extensions.worktreeConfig` | 22 | 0.3 | 7 | 22 | 22 | `commands/dispatch.py:dispatch_once` 22 |
| `-C <tmp>/proj config --worktree --get core.hooksPath` | 22 | 0.3 | 7 | 22 | 22 | `commands/dispatch.py:dispatch_once` 22 |
| `-C <tmp>/proj config --local --get core.hooksPath` | 22 | 0.3 | 7 | 22 | 22 | `commands/dispatch.py:dispatch_once` 22 |
| `-C <tmp>/proj worktree list --porcelain` | 22 | 0.3 | 7 | 22 | 22 | `commands/dispatch.py:dispatch_once` 22 |
| `-C <tmp>/proj ls-files --error-unmatch .githooks/pre-commit` | 22 | 0.3 | 7 | 22 | 22 | `commands/dispatch.py:dispatch_once` 22 |
| `ls-files --error-unmatch cc_tasks/b.md` | 16 | 0.2 | 9 | 16 | 13 | `commands/dispatch.py:evaluate_queue` 16 |
| `rev-parse --verify --quiet main^{commit}` | 13 | 0.2 | 10 | 12 | 6 | `commands/dispatch_worktree.py:_merge` 13 |
| `status --porcelain -- .gitattributes` | 13 | 0.2 | 4 | 13 | 13 | `commands/dispatch.py:_declare_union` 13 |
| `check-attr merge -- seldon_events.jsonl` | 13 | 0.2 | 8 | 13 | 9 | `commands/dispatch.py:evaluate_queue` 9; `commands/dispatch.py:dispatch_status` 3; `commands/dispatch.py:_declare_union` 1 |
