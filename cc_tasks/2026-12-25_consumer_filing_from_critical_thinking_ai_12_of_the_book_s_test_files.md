# Consumer filing from critical-thinking-ai: 12 of the book's test files hold rules any repository's suite, scripts or pages would need

**Kind:** filing
**Filed by:** critical-thinking-ai
**Date:** 2026-12-24
**Reporter:** critical-thinking-ai CTAI-157 (dispatched), after SEL-189 ADDENDUM 01.

## What was experienced

CTAI-157 looked for the owner of each machinery check in the book's suite, to drop the copies. Seldon's tests hold one of them, the link a worktree gets to the
primary (`tests/test_sel017_links_hook_parts.py`, `tests/test_sel037_worktree_links_exports.py`), and the book's copy is gone. The search
was by term over seldon's tests, not a reading of every body. For these no same check was found, so they stay in the book:

| The rule | The book's test files |
|---|---|
| a test that loads a script leaves no module, path or environment variable behind for the next test | test_ctai059, ctai139 (with `tests/script_isolation.py`) |
| no script or config names a home folder or a worktree | test_review006f2_portability |
| every stopgap in the code is in a register with what removes it, and a spent one refuses to run | test_review006f2_one_off_writers, ctai113 |
| every config key is read by some code, and every client applies one network rule | test_review005f2, review007f2 |
| every generated file is what its generator writes today, and is checked from one place | test_the_pages_order_renders_every_checked_generated_file, ctai104, review010f1 |
| a chapter's sentences agree with the record of what each rests on | test_ctai080, ctai081 |

The generated-file check of one chapter was run from up to five test files before today. It is one declared list here now
(`tests/test_every_generated_file_is_current.py`), 44 generators in about 100 s.

## Evidence (critical-thinking-ai, on CTAI-157's branch until it lands)

- `docs/evidence/ctai157/list.md`: every file, its class, seconds and claim, and the owner table.
