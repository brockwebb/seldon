# ADDENDUM 01: five of the seven failures have their cause

**Date:** 2026-12-25. **By:** Desktop thread FCT-40.

1. **The five of 2026-12-25 are explained.** SEL-298's session ran a mistyped `pkill` at 05:12:39 EST and it ended Neo4j. The record is the "Incident" section of SEL-298's RESULT. SEL-302 removes the cause.
   Confirm it from that section and one refusal line in each store. Do not investigate it again.
2. **Memory was not the cause.** FCT-39's handoff and its night log say it was. Swap was 21.2 GB at 05:02 and had been at 31.2 GB at 04:35, when nothing died (factory `state/machine_reading.jsonl`).
   The processes that died ended on SIGTERM.
3. **What is left is the two of 2026-12-09** (aacps-ai-policy line 191, critical-thinking-ai line 5052, both at 14:06 UTC). Find what ended or restarted Neo4j then. Start with `pkill`, `killall` and `kill` calls in that hour's session logs.
   If the record does not say, write "not established" and stop there.
4. In `## Fixes already filed by others`, list SEL-302. File a new fix only for what item 3 finds.
