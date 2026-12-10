# SEL-219 Part B: not built

Part B was not built. Part A refuted it: one whole-suite run made 99 register reads, under the plan's line of 100 reads
(`prediction.md`). At most 61 of those reads could be avoided, 59 to 128 s at the plan's 2.1 s per read. No file under
`seldon/` or `tests/` was changed, so there are no seconds to compare before and after.
