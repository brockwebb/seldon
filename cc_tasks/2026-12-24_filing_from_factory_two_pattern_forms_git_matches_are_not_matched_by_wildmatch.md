# Filing from factory: seldon's path matcher does not match two pattern forms that git matches, so such a protected path would protect nothing

**Kind:** filing
**Filed by:** factory
**Reply wanted:** no
**Date:** 2026-12-24. **Author:** factory OODA-562 (the coordinator's check-in), from factory FAC-582, whose review runs found it.
Governing: seldon AD-038-R49 (protected paths and governed-commit globs) as built in `seldon/core/wildmatch.py` (`_class`), last changed at `b3df95ff`.
**Failure class:** none (no class holds seldon/core/wildmatch.py) | seen before: first | cause: `_class` ends a bracket expression at the first `]`, so it reads neither a POSIX class nor an escaped `]` (record: seldon/core/wildmatch.py `_class`) | change: none in factory | sfv: none (a deterministic reader applied a wrong rule)

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

Run on 2026-12-24 with seldon's working copy, and with `git check-ignore -v` in an empty repository:

| Pattern | Path | git | `wildmatch.match` |
|---|---|---|---|
| `a[[:digit:]].txt` | `a1.txt` | matches | False |
| `a[\]]b` | `a]b` | matches | False |
| `for_operator/[0-9]*.md` | `for_operator/2026.md` | not run | True |

The module says it matches as git does. `validate` accepts both patterns without an error, so nothing tells the person who wrote one.

## 2. How much it matters

Little today. Factory searched every registered repository's `seldon.yaml` for a POSIX class or an escaped bracket and found none. The harm would come with the first
protected path written that way: it loads, and it protects nothing.

## 3. What factory asks for

Seldon decides whether to match these forms, to refuse them when the configuration loads, or to record why neither. It is not urgent. No reply is needed.
