# Verdict work: tokens per note (SEL-140 step 3)

Read from `verdict_work_actuals.txt` (tokens over all sessions, at each session's last stop gate). Only tasks that are
verdict work on a counted number of notes; SEL-084 and SEL-088 built code and are not in the class; SEL-099's one
session stopped on a block verdict (57,807) and did not finish, so it is left out (it would lower the median).

| task | notes | tokens | per note |
|---|---:|---:|---:|
| factory FAC-168 | 1 | 86,825 | 86,825 |
| critical-thinking-ai CTAI-040 | 1 | 93,464 | 93,464 |
| seldon SEL-082 | 1 | 118,275 | 118,275 |
| seldon SEL-094 | 3 | 395,137 (two sessions) | 131,712 |

n = 4. Median per note 105,870 ((93,464 + 118,275) / 2). Max 131,712.

Chosen: 150,000 a note, the max rounded up to the next 50,000. With n = 4 the class's top is taken rather than a
percentile (reference-class forecasting, Flyvbjerg 2006). The stop gate's ceiling is 1.2 times the estimate (660,000
for 550,000 and 1,980,000 for 1,650,000 in the file), so one note's ceiling is 180,000, above every run in the class.

Batch sizes at the new value: 13 notes 1.95M (under a 2.0M band; SQ-169 was 7.15M), 22 notes 3.3M (under
hazbrief-mcp's 10.0M; HB-262 was 12.1M).
