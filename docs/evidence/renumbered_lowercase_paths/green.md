# SEL-251 green: the new tests and every existing test file naming `rereferenced` or `number_taken`

Run by `sh /tmp/sel251_green.sh` (pytest through `python -m dotenv -f <primary>/.env run`, the file list from `grep -l 'rereferenced\|number_taken' tests/*.py`), on the task branch after the change to `seldon/core/ooda.py`. Red first: before the change 7 of the 8 new tests failed (6 on `TypeError: rereferenced() got an unexpected keyword argument 'project_dir'`, the repair test on its assertion); only `test_without_a_project_dir_no_lowercase_path_is_carried` passed, as it pins the old behaviour.

```
files: tests/test_a_renumbered_task_carries_its_own_lowercase_paths.py tests/test_default_name_keeps_the_task_token.py tests/test_num001r_task_numbers_allocated.py tests/test_one_piece_of_work_filed_once.py tests/test_plan_item_filed_once.py tests/test_sel014r_registration_retry.py tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py tests/test_sel071_part_a.py 
........................................................................ [ 44%]
........................................................................ [ 89%]
.................                                                        [100%]
161 passed in 84.58s (0:01:24)
EXIT 0
```

## After: the before-state lines, with a project dir where neither path exists

## Input

```
**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai100/, scripts/ctai100/
- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai100/spot_check.md"` passes.
Glob and read every sibling `*CTAI-100*ADDENDUM*.md` first.
```

## Output

```
**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai102/, scripts/ctai102/
- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai102/spot_check.md"` passes.
Glob and read every sibling `*CTAI-102*ADDENDUM*.md` first.
```

## Changes (3)

- line 1: `**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai100/, scripts/ctai100/` -> `**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai102/, scripts/ctai102/`
- line 2: `- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai100/spot_check.md"` passes.` -> `- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai102/spot_check.md"` passes.`
- line 3: `Glob and read every sibling `*CTAI-100*ADDENDUM*.md` first.` -> `Glob and read every sibling `*CTAI-102*ADDENDUM*.md` first.`
