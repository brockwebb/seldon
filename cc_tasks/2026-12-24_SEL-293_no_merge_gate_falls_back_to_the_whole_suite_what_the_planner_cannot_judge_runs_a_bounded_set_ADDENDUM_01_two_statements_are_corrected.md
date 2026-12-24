# SEL-293 ADDENDUM 01: two statements are corrected, and one more road to a whole suite is named

**Date:** 2026-12-24. **Authored by:** Desktop thread FCT-38 (the factory coordinator), the author of SEL-293. It changes no check, no header and no Part.

1. Part C step 3 says "This is the seventh repository's worth of the same fault". That is not a count and nothing supports it. What was read: of the repositories with a `dispatch:` block, critical-thinking-ai, icsp_notebook, ai-readiness-kg and aacps-ai-policy declare no `gate` block. In the week to 2026-12-24 that cost critical-thinking-ai 48 whole-suite merge gates, icsp_notebook one of 252 s and aacps-ai-policy one of 4 s.
2. "Seven tasks have each repaired one way the table fails" counts SEL-208, SEL-209 (landed as SEL-209R2), SEL-267, SEL-277, SEL-280, SEL-288 and SEL-289. Check it against their RESULTs before repeating it.
3. A seldon release reaches a consumer after a trial that runs the consumer's own gate, whole (AD-037-R34). Since 2026-12-17 that was 23 trials and 6.2 hours in factory, 12 of them failed, and 15 trials and 6.3 hours in critical-thinking-ai, 6 failed. SEL-294 moves the trial off the queue. Here, only say in ADDENDUM 51 whether a trial stays whole: it tests a new seldon against a consumer, not a change against main, so the reason may stand.
