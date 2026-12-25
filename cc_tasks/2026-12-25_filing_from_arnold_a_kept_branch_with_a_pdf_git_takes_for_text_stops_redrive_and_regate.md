# Filing from arnold: a kept branch that holds a PDF git takes for text stops redrive and regate on every pass

**Kind:** filing
**Filed by:** arnold
**Status:** proposed
**Date:** 2026-12-25. Written by arnold task 5930a079, whose addendum 01 item 4 asks for it.

## Observed

arnold's dispatcher printed this on 20 passes, 11:06:59Z to 12:49:03Z on 2026-12-25 (`arnold/logs/seldon_dispatch.log`):

> redrive: automatic redrive NOT done: 'utf-8' codec can't decode byte 0xf6 in position 4165822: invalid start byte
> regate: NOT done: UnicodeDecodeError: 'utf-8' codec can't decode byte 0xf6 in position 4165822: invalid start byte

While it lasts, no blocked task of the project is redriven or regated, not only the one with the file.

## Cause

`_branch_diff_key` (`seldon/commands/dispatch_worktree.py:4670`) hashes `WT.git(wt, "diff", "--binary", fork, "HEAD").stdout`, which is decoded as strict UTF-8. The `.encode("utf-8", "surrogateescape")` after it never runs, because the decode fails first.

`--binary` does not help: git takes a file for text when its first bytes hold no NUL. The kept branch `worktree-giggly-kindling-galaxy` (task 6a74e872) adds `JP285675.pdf`, whose second line is `%\xf6\xe4\xfc\xdf`. Any file in Latin-1 would do the same.

Shown by experiment: with `*.pdf binary` given to git through `core.attributesFile`, the same diff decodes.

## What arnold asks

1. Read that diff as bytes and hash the bytes.
2. A test: a kept branch that adds a file with the byte `0xf6` and no NUL gets a key, and `regates_awaited` returns. It fails today.
3. One candidate that cannot be read is reported by its task id, and the others are still read.

Not checked: other callers of `WT.git` that read file content.

## What arnold did on its side

`.gitattributes` now has `*.pdf binary`. That covers PDFs in arnold only.

## How arnold will see that it worked

No line with `NOT done: 'utf-8' codec` in `logs/seldon_dispatch.log`.
