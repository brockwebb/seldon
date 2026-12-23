# SEL-282: the families after the fix

2026-12-23, `seldon prior-art verify` run from this branch on each family's base note, four at once on a busy host (load
average 38 on 10 cores). Same served index, same squiddy (`fcb6b26f`) as `before.md`.

| Family | Verdict | Receipts | `pass` | `pass (earlier segment rule)` | other passing | failing | Seconds | Ledger event |
|---|---|---:|---:|---:|---:|---:|---:|---|
| AD-034 | exit 0, pass | 216 | 193 | 10 | 13 | 0 | 397 | `36d6d990` |
| AD-037 | exit 0, pass | 148 | 134 | 2 | 12 | 0 | 399 | `a6dda186` |
| AD-038 | exit 0, pass | 137 | 123 | 8 | 6 | 0 | 289 | `79f4246d` |
| AD-036 | exit 0, pass | 384 | 344 | 19 | 21 | 0 | 445 | `75e2326b` |

No receipt still fails, so none is listed. The 10, 2 and 8 that pass under the earlier rule are the 20 that failed. Their rows were
returned by squiddy's search under its default before SQ-240, on the same release, with every cited row in that one search. "Other
passing" is `pass (superseded)` and self-citations, which the change does not touch. AD-036 is here because ADDENDUM 33 joins its family.

## Every seldon-biblio receipt in seldon's notes

`tools/judge_all.py` judged all 128 seldon-biblio receipts under `docs/design/` with the fixed code (128, where `before.md` has
123, because it reads the date-named notes too):

| Index | `pass` | `pass (earlier segment rule)` | failing |
|---|---:|---:|---:|
| served | 72 | 56 | 0 |
| rebuilt, as after a newer release | 72 | 56 | 0 |

It covers the graph receipts of AD-013, AD-031, AD-032, AD-033, AD-040 and AD-041, whose whole families were not re-verified here.
