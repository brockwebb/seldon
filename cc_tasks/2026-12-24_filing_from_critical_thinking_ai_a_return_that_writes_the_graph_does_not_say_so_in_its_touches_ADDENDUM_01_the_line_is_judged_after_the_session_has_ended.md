# ADDENDUM 01 to filing e75d03c7: a return's Touches line is also judged too late, and finished work was blocked by it

**Date:** 2026-12-25. **Author:** factory OODA-594 (the coordinator's check-in), change 1.

The filing says a return's Touches can leave out what the return writes. The same line has a second fault, met today. Whoever answers this filing should settle both, because both are about who judges that line, and when.

**Failure class:** kind:return_unfiled | seen before: 12 (seldon:SEL-106, seldon:SEL-112, seldon:SEL-113, seldon:SEL-115, squiddy:SQ-180, seldon:SEL-116, seldon:SEL-124, squiddy:SQ-190, ...) | cause: `section_refusal` judges the owned headers, After, Edit needed and Nothing to build, and no candidacy header a section may set, so a Touches line that the consumer's registration refuses passes the Stop gate (record: seldon/core/returns.py `section_refusal`) | change: removes the cause | sfv: T5

## What was observed

- squiddy SQ-267 (`36da6f1a`) answered critical-thinking-ai's filing `fe9556d1`. Its RESULT's section carried `**Touches:** nothing in ...; this is an answer, and it asks for no change.`
- Its Stop gate passed at 2026-12-25T16:16:21Z. The merged finish then blocked the task `return_unfiled` at 16:17:07Z: critical-thinking-ai refused the return, `concurrency_undeclared`.
- The session was gone, so it could not correct one line. SQ-267 merged on a bounded gate, so `seldon cc complete` may refuse it too (AD-034-R41). A second squiddy task now repairs it.
- `seldon cc return 36da6f1a --dry-run` prints the return with that line and does not refuse it.

This is the one instance since SEL-124, which made the Stop gate judge the section "as the merged finish will judge it". SEL-284 added that for After. The other headers a section may set (Touches, Exclusive, Spend, Network, Parts) are still judged only at registration.

## What is asked

1. The Stop gate judges the return as it would be written, with the reading the consumer's registration uses and the consumer's own configuration, and names the header and the reason. The session then corrects it before it ends.
2. `seldon cc return --dry-run` refuses what the real run would refuse.
3. The number that shows it held: `return_unfiled` blocks whose reason is a header of the section, wanted 0 after the release.
