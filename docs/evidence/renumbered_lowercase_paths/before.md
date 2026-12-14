# SEL-251 before state: `rereferenced` at the base (at 0d990141)

Produced by `PYTHONPATH=. /opt/anaconda3/bin/python /tmp/sel251_before.py` (the script is kept beside this file). Lines 1 and 2 are CTAI-102's lines 13 and 35 as the filing quotes them (section 1); line 3 is a glob line. Old token `CTAI-100`, new `CTAI-102`.

## Input

```
**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai100/, scripts/ctai100/
- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai100/spot_check.md"` passes.
Glob and read every sibling `*CTAI-100*ADDENDUM*.md` first.
```

## Output

```
**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai100/, scripts/ctai100/
- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai100/spot_check.md"` passes.
Glob and read every sibling `*CTAI-102*ADDENDUM*.md` first.
```

## Changes (1)

- line 3: `Glob and read every sibling `*CTAI-100*ADDENDUM*.md` first.` -> `Glob and read every sibling `*CTAI-102*ADDENDUM*.md` first.`

Only the glob line changes: both `ctai100` path segments are kept, confirming the filing's cause (ooda.py token built from the upper-case hyphenated code, applied only inside a glob word).
