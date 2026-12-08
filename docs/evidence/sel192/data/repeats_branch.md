| file | tests | wall s | git calls | git s | reads | writes | repeats | of calls | repeat s | same-process repeats | in-pass repeats | changed (no git write) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test_dispatch_launch | 35 | 348 | 2789 | 115.8 | 2370 | 419 | 1029 | 36.9 % | 18.5 | 1029 (18.5 s) | 0 (0.0 s) | 12 |
| test_dispatch_parallel | 15 | 342 | 3807 | 164.1 | 3352 | 455 | 1310 | 34.4 % | 22.3 | 1116 (19.0 s) | 0 (0.0 s) | 27 |
| test_sel024_gate_record | 24 | 134 | 1284 | 67.5 | 925 | 359 | 108 | 8.4 % | 1.8 | 103 (1.8 s) | 0 (0.0 s) | 11 |
| test_sel054_identity_and_controls | 21 | 365 | 561 | 31.9 | 398 | 163 | 82 | 14.6 % | 1.9 | 82 (1.9 s) | 0 (0.0 s) | 4 |
| test_sel098_kept_hold | 13 | 205 | 1351 | 64.8 | 1135 | 216 | 512 | 37.9 % | 9.3 | 439 (8.0 s) | 0 (0.0 s) | 10 |
| **all five** | 108 | 1394 | 9792 | 444.2 | 8180 | 1612 | 3041 | 31.1 % | 53.9 | 2769 (49.1 s) | 0 (0.0 s) | 64 |

stdin-fed reads (never counted as repeats): 0; first askings: 5075; git calls made inside hooks, outside the shim (untimed, not in any row): 5067
repeats share of calls: 31.1 %; of reads: 37.2 %; repeat seconds share of the files' wall: 3.9 %; in-pass same-process repeat seconds share of wall: 0.0 %

## By verb

| verb | first | repeat | changed | write | stdin |
|---|---:|---:|---:|---:|---:|
| `rev-parse` | 1717 | 1783 | 23 | 0 | 0 |
| `config` | 952 | 222 | 0 | 408 | 0 |
| `status` | 728 | 500 | 41 | 0 | 0 |
| `check-ignore` | 310 | 178 | 0 | 0 | 0 |
| `commit` | 0 | 0 | 0 | 355 | 0 |
| `add` | 0 | 0 | 0 | 353 | 0 |
| `show` | 306 | 16 | 0 | 0 | 0 |
| `ls-files` | 195 | 124 | 0 | 0 | 0 |
| `check-attr` | 240 | 63 | 0 | 0 | 0 |
| `worktree` | 132 | 22 | 0 | 114 | 0 |
| `merge-base` | 140 | 39 | 0 | 0 | 0 |
| `diff` | 131 | 40 | 0 | 0 | 0 |
| `push` | 0 | 0 | 0 | 157 | 0 |
| `rev-list` | 118 | 24 | 0 | 0 | 0 |
| `init` | 0 | 0 | 0 | 105 | 0 |
| `ls-tree` | 65 | 27 | 0 | 0 | 0 |
| `rebase` | 0 | 0 | 0 | 43 | 0 |
| `cat-file` | 33 | 2 | 0 | 0 | 0 |
| `merge` | 0 | 0 | 0 | 33 | 0 |
| `remote` | 0 | 0 | 0 | 29 | 0 |
| `checkout` | 0 | 0 | 0 | 14 | 0 |
| `log` | 7 | 1 | 0 | 0 | 0 |
| `branch` | 1 | 0 | 0 | 1 | 0 |

## The repeated questions, most repeated first (top 30)

| question | repeats | s | tests reaching it | same process | in pass | asked from (top 3) |
|---|---:|---:|---:|---:|---:|---|
| `rev-parse --path-format=absolute --git-common-dir` | 1320 | 23.0 | 37 | 1053 | 0 | `(no seldon frame)` 1320 |
| `rev-parse --abbrev-ref HEAD` | 238 | 4.3 | 49 | 237 | 0 | `(no seldon frame)` 238 |
| `status --porcelain -z` | 207 | 4.0 | 29 | 207 | 0 | `(no seldon frame)` 207 |
| `--no-optional-locks status --porcelain` | 203 | 4.0 | 47 | 203 | 0 | `(no seldon frame)` 203 |
| `-C <tmp>/proj check-ignore -q -- seldon_events.jsonl` | 151 | 2.5 | 49 | 151 | 0 | `(no seldon frame)` 151 |
| `-C <tmp>/proj config --get core.hooksPath` | 112 | 1.6 | 52 | 112 | 0 | `(no seldon frame)` 112 |
| `rev-parse HEAD` | 82 | 1.6 | 30 | 82 | 0 | `(no seldon frame)` 82 |
| `--no-optional-locks status --porcelain -z --untracked-files=all` | 45 | 0.7 | 16 | 45 | 0 | `(no seldon frame)` 45 |
| `ls-files --error-unmatch cc_tasks/t1.md` | 37 | 0.6 | 13 | 37 | 0 | `(no seldon frame)` 37 |
| `rev-parse --verify --quiet HEAD^{commit}` | 35 | 0.7 | 26 | 35 | 0 | `(no seldon frame)` 35 |
| `-C <tmp>/proj rev-parse --show-toplevel` | 34 | 0.5 | 14 | 34 | 0 | `(no seldon frame)` 34 |
| `status --porcelain --ignored` | 32 | 0.7 | 25 | 32 | 0 | `(no seldon frame)` 32 |
| `merge-base HEAD <sha>` | 30 | 0.6 | 19 | 30 | 0 | `(no seldon frame)` 30 |
| `diff --name-only --no-renames <sha> HEAD` | 29 | 0.5 | 18 | 29 | 0 | `(no seldon frame)` 29 |
| `check-ignore -q -- .claude/worktrees/cli-named` | 27 | 0.4 | 15 | 27 | 0 | `(no seldon frame)` 27 |
| `ls-tree -r -l -z main` | 27 | 0.5 | 15 | 27 | 0 | `(no seldon frame)` 27 |
| `rev-list --count @{u}..HEAD` | 24 | 0.4 | 9 | 24 | 0 | `(no seldon frame)` 24 |
| `rev-parse HEAD^{tree}` | 23 | 0.4 | 18 | 23 | 0 | `(no seldon frame)` 23 |
| `-C <tmp>/proj config --show-scope --get core.hooksPath` | 22 | 0.4 | 7 | 22 | 0 | `(no seldon frame)` 22 |
| `-C <tmp>/proj config --get seldon.python` | 22 | 0.3 | 7 | 22 | 0 | `(no seldon frame)` 22 |
| `-C <tmp>/proj rev-parse --git-path hooks` | 22 | 0.3 | 7 | 22 | 0 | `(no seldon frame)` 22 |
| `-C <tmp>/proj config --get extensions.worktreeConfig` | 22 | 0.3 | 7 | 22 | 0 | `(no seldon frame)` 22 |
| `-C <tmp>/proj config --worktree --get core.hooksPath` | 22 | 0.3 | 7 | 22 | 0 | `(no seldon frame)` 22 |
| `-C <tmp>/proj config --local --get core.hooksPath` | 22 | 0.3 | 7 | 22 | 0 | `(no seldon frame)` 22 |
| `-C <tmp>/proj worktree list --porcelain` | 22 | 0.3 | 7 | 22 | 0 | `(no seldon frame)` 22 |
| `-C <tmp>/proj ls-files --error-unmatch .githooks/pre-commit` | 22 | 0.3 | 7 | 22 | 0 | `(no seldon frame)` 22 |
| `ls-files --error-unmatch cc_tasks/b.md` | 16 | 0.3 | 9 | 16 | 0 | `(no seldon frame)` 16 |
| `rev-parse --verify --quiet main^{commit}` | 15 | 0.2 | 10 | 14 | 0 | `(no seldon frame)` 15 |
| `status --porcelain -- .gitattributes` | 13 | 0.2 | 4 | 13 | 0 | `(no seldon frame)` 13 |
| `check-attr merge -- seldon_events.jsonl` | 13 | 0.6 | 8 | 13 | 0 | `(no seldon frame)` 13 |
