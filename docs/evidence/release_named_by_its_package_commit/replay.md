# SEL-333: predicted beside actual

**What was run.** `replay.py` with the changed `seldon/release.py`, over every merge seldon's dispatcher recorded from
2026-12-13 to the morning of 2026-12-27 (113), on seldon's own store and git. Read only. Output: `replay.txt`. The prediction
was written first, in `prediction.md`. Two full runs gave the same numbers; the script's default compares three neighbours, for a quick repeat.

| Question | Predicted | Actual |
|---|---|---|
| the release named at a merge holds that merge | all | 113 of 113 |
| the release one package commit older is refused | all | 113 of 113 |
| the release promoted next after SEL-319, SEL-320 and SEL-325 holds each | 3 of 3 | 3 of 3 (the old test: 0 of 3) |
| each merge against the ten releases built before and after it: disagreements with a separate git walk | 0 | 0 of 2,093 pairs (1,102 held, 991 refused) |

**Which rows are evidence.** The first row follows from the rule itself, because the same function now names both commits. The
last two do not: they use the releases that were really built, and a walk (`git rev-list --full-history`) the code does not use.

The hypothesis stands: no release that lacks a package commit of a merge is read as holding it, and none built from a merge is
refused.

**The task's count was 111.** Two more tasks have merged since it was written.
