# Which readers in `seldon/` take file content or a patch from git as strict text

Read on 2026-12-27 at `a64b12bc`. Strict text means `subprocess` with `text=True` and no `errors`: one byte that is not UTF-8
raises `UnicodeDecodeError`.

## Content or a patch

| Reader | Can such a byte reach it | What failed | Now |
|---|---|---|---|
| `commands/dispatch_worktree.py` `_branch_diff_key` (`diff --binary`) | yes, any such file on a kept branch | the whole redrive and re-gate step | hashes bytes |
| `core/gate_reach.py` `changed_lines` (`diff -U0` of one `.py`) | yes, a source file with a coding line, or a bad byte in a comment | the gate's plan for that change | closed in `WT.git` |
| `core/events.py` `cut_over_commit` as `_in_history` calls it (`show <rev>:./seldon.yaml`) | only from a past `seldon.yaml` that was not UTF-8 | the read of a project whose event store is missing | open, not in Touches |
| `core/prior_art.py` `at_commit` (`show <commit>:<control file>`; git gives bytes, then a strict decode) | only from a control file or register that is not UTF-8, which its own loader refuses too | a prior-art read at a past release | open, not in Touches |

These read content and were already safe, as bytes or with `errors`: `WT.show` and its callers, `completion_gate` (SEL-273),
`gate_record`, `reconcile._head_bytes`, `hooks` blobs, `event_ref`, `prior_art` `cat-file` and `append_state`, `dispatch.py`'s store
read. `cat-file -e` and `diff --quiet` print nothing. `diff --name-only` without `-z` quotes such a path, so it prints ASCII.

## Names, subjects and hook output, not content

A byte that is not UTF-8 can still reach these strict helpers from a path listed with `-z`, a commit subject, or what a hook
prints: `dispatch.git`, `hooks._git`, `reconcile._git`, `recall._git_lines`, `recall_audit`, `gate_record._git`, `returns._git`,
`cc._git`, `result._git_out`, `project_new._git`, `release._git`, `models._git`, `stations`, `handoff`. None has been seen to fail.
macOS does not store such a file name. All are outside this task's Touches.

## How far it reached

Tracked files that git takes for text (no NUL in the first 8000 bytes) and that are not UTF-8, on 2026-12-27: arnold 8, all PDFs;
ai-readiness-kg 27; factory, squiddy and seldon 0. `arnold/logs/seldon_dispatch.log` holds 42 of the two lines, 21 passes.
