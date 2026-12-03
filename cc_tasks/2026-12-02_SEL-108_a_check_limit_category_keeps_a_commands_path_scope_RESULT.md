# RESULT: SEL-108, a check-limit category keeps a command's path scope

**Branch:** `worktree-jiggly-orbiting-forest` (base `1507927f`). Fix commit `b00792b9`.
**Addenda:** none. A glob for `2026-12-02_SEL-108_a_check_limit_category_keeps_a_commands_path_scope_ADDENDUM*.md`
matched no file.

Recall used: none
Spend: 98,050 tokens at Part A's boundary (`seldon dispatch part-complete --part A`, wall 1,880 s), against the task's est. 300k.

## Red, then green

`tests/test_sel108_check_limit_path_scope.py` ran red first on the pre-fix code (`1507927f`): 6 failed, 5 passed.
The 5 that passed are the "one shape is one category" cases and the path-count case. The old masking already kept one
`<path>` per path argument, so the count of path arguments was already in the key. The 6 failures:

- **Step 1.** `limit_for("python -m pytest tests/ -q", ...)` over 22 single-file passes at 5 s gave `n` 22,
  `basis: computed`, `stop_s` 10.0. That is REVIEW-009 F-06 as reported.
- **Shapes.** Directory vs file, file vs node id, and a file's suffix were one category.
- **Step 2.** `sh -c 'cd tests/ && python -m pytest tests/ -q'` and `sh -c '! git diff ... | grep -q .'` were one
  category.
- **The masked form.** `mask_command`'s output had the old form.

After the fix all 11 pass. Acceptance `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p
no:cacheprovider -k "sel108 or sel095"` passes: 55 passed, 4872 deselected. pyflakes is clean on both files.

## Part A

All of it is in `seldon/core/check_limits.py`'s category section.

1. **A path masks to its shape** (`_path_shape`). The masks are:
   - `<node>` for a pytest node id (`::`).
   - `<dir>` for a token ending in `/`.
   - `<file.SUFFIX>` for a last component with a suffix (`<file.py>`, `<file.md>`).
   - `<path>` for a path whose text does not say which (`/opt/anaconda3/bin/python`, `seldon/core`).

   The category is computed from text alone; the store is read later, in another tree, so the filesystem is not
   consulted. Each path is still one token, so the count of path arguments stays in the key.
2. **A shell's `-c` string is a command.** `sh`, `bash`, `zsh`, `dash` or `ksh`, by basename, followed by an option
   word carrying `c` (`-c`, `-ec`, `-lc`). The next token is re-split and masked recursively by `mask_command`, then
   quoted. `/bin/sh -ec 'test -f docs/a.md && pytest tests/'` masks to `<path> -ec 'test -f <file.md> && pytest <dir>'`.
3. **A token with whitespace is not a path.** Before this change `python -c "<program>"` masked the whole program to
   `<path>` whenever it held a `/` or ended in a listed suffix, so every such program was one category. It is the
   same defect as the `sh -c` string. Such a token is now kept, with its ids, hashes and dates masked. A program
   string is not shell words, so it is not re-split.
4. **SEL-095's own pins changed with the rule.**
   - `test_check_limit_with_25_passes_is_the_computed_look_and_stop` now expects
     `python -m pytest <file.py> -q`.
   - `test_check_limit_category_masks_paths_ids_hashes_and_dates` no longer asserts that a node id and a file are
     one category, which this task reverses on purpose. Its masked form is now `<path> <file.py>
     --record=<file.yaml>`.

**Within R50.** AD-034-R50 says the category is "the command with paths, ids, hashes and dates masked". A path
masked to its shape is still masked, and a shell string masked word by word is that command masked, so R50's
wording holds and no erratum is recorded. The module docstring now states the shape rule and its basis. The basis
is the exchangeability that `min_samples`' 1/(n + 1) argument requires, and RFC 6298's one estimator per path.

**Not changed (the task's bounds).** The stop rule, the back-off, the nested ceilings (F-07 stays recorded, not
worked) and the evidence reader (SEL-107) are not changed.

**Residual, stated.**
- Two different directories (`tests/sel/` and `tests/other/`) are still one `<dir>` category. The task names the
  shape as the thing to keep, and the live store has no `<dir>` category with two directories (census below).
- An extensionless path (`<path>`) still pools an executable with a directory written without its trailing slash.

## Step 4: live categories the new masking splits

Seldon's store was read once (`read_events` on the primary checkout, by `/tmp/sel108_census2.py`, with the pre-fix
module from `git show HEAD:seldon/core/check_limits.py`). No data was written.

- The store held 18,346 events, with 319 passing check rows (samples) over 191 distinct commands.
- **The old masking had 56 categories; the new one has 88.** 6 old categories split into 38 new ones. No new
  category merges two old ones, so the new masking is a strict refinement and can only lower a category's `n`.
  Below 20 samples a lower `n` loosens the limit and never tightens it (DN-013 4.5).

| Old category | New categories |
|---|---|
| `sh -c <path>` | 22 |
| `test -f <path>` | 5 |
| `python -c <path>` | 4 |
| `test -s <path>` | 3 |
| `grep -q <hash> <path>` | 2 |
| `python -m pytest <path> -q -p no:cacheprovider` | 2 (a node id apart from the files) |

- **Old categories at 20 or more samples (`basis: computed`):**
  - `pytest <path> -q`: 35 samples.
  - `sh -c <path>`: 73 samples, pooling 48 different shell programs.
  - `test -f <path>`: 84 samples.
- **New categories at 20 or more samples:**
  - `pytest <file.py> -q`: 35 samples.
  - `test -f <file.md>`: 58 samples.

  The 73 pooled `sh -c` samples no longer give one computed stop to 48 different programs.

## Full suite

The suite ran on fix commit `b00792b9`:

```
python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -n 6
```

It was detached in its own session and polled to its end. Result: **4919 passed, 8 skipped in 1514 s (25 min)**,
with no failure. A census of the store's `<dir>` and `<path>` categories found none that pools two different
directories. The multi-command categories left are the same-shape pools R50 intends: the review-findings check over
different records, and pytest over different files.
