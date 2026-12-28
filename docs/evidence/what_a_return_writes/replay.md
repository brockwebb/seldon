# What a received return writes: the replay (SEL-347 Part A step 2)

Run 2026-12-27 by `replay.py` over critical-thinking-ai's store and task files, since 2026-12-18. The prediction and the rule
that decides were committed first (`prediction.md`). Nothing was written there, and no model was called.

| Quantity | Predicted | Read |
|---|---|---|
| Returns that ran on the default Touches | 20 | 13 |
| Of them, wrote the graph | 10 | 10 |
| Of them, wrote none | 10 | 3 (CTAI-087, 176, 187) |
| Pairs that would have waited | not predicted | 69 |
| Of them, both wrote the graph, so the wait was needed | more than half | 38 (55 %) |
| Of them, waited for nothing | less than half | 31 (45 %) |

**Decision, by the committed rule: build it.** Ten of thirteen returns wrote the graph with a Touches that did not say so.
The share of needed waits passed narrowly, and all 31 idle pairs have
CTAI-087, 176 or 187 in them. A section that sets its own Touches spares such a return the wait.

## What the counts do and do not say

- **The book had one lane until 2026-12-25.** Before that a pair is what two lanes would have met, not what happened.
- **A pair is counted, its delay is not.** The minutes are how long one ran while the other was open. A return waits once for
  the queue, not once for each pair, so the hours do not add up to a delay.
- **The other task's waits on tasks elsewhere are not read,** so some pairs could not have run together anyway. This
  can only lower both counts.
- **"Wrote the graph" for a default return** is the finish's own `undeclared_writes`, exact. For a task that names the graph it
  is the graph files in its merge's commits, which can hold a neighbour's commit. A second count, of commits whose message
  names the task, agreed for every task in the table but two. CTAI-120 landed CTAI-118's kept work, graph files included.
  REVIEW-019-F1's own fix changed one graph file.
- **A shared folder is not a conflict** (AD-034 ADDENDUM 22). "Needed" here means the book's own rule: two tasks that write
  the graph are never run at once (critical-thinking-ai:CTAI-179-OPT-IN).

## The output, whole

```
returns registered since 2026-12-18T00:00:00Z: 19; returns that ran since then: 16 (0 with no merged finish: none)

| Return | Touches | Graph files written |
|---|---|---|
| CTAI-087 | default | 0 |
| CTAI-105 | default | 2 |
| CTAI-107 | default | 1 |
| CTAI-125 | default | 41 |
| CTAI-128 | default | 36 |
| CTAI-135 | default | 58 |
| CTAI-147 | default | 43 |
| CTAI-149 | default | 99 |
| CTAI-151 | default | 74 |
| CTAI-187 | default | 0 |
| CTAI-186R | its section's, names the graph | 52 |
| CTAI-174 | default | 96 |
| CTAI-196 | its section's, names the graph | 5 |
| CTAI-176 | default | 0 |
| CTAI-199 | its section's, names the graph | 1 |
| CTAI-209 | default | 1 |

default Touches: 13; wrote the graph: 10; did not: 3

| Default return | Other writer | Return wrote the graph | Other wrote the graph | Minutes |
|---|---|---|---|---|
| CTAI-087 | CTAI-107 | no | yes | 23 |
| CTAI-087 | CTAI-116 | no | yes | 109 |
| CTAI-087 | CTAI-117 | no | yes | 135 |
| CTAI-087 | CTAI-118 | no | yes | 115 |
| CTAI-087 | CTAI-119R | no | yes | 246 |
| CTAI-087 | CTAI-120 | no | yes | 30 |
| CTAI-087 | CTAI-121 | no | yes | 185 |
| CTAI-087 | CTAI-122 | no | yes | 142 |
| CTAI-087 | CTAI-123 | no | yes | 71 |
| CTAI-087 | CTAI-125 | no | yes | 23 |
| CTAI-105 | CTAI-116 | yes | yes | 109 |
| CTAI-105 | CTAI-117 | yes | yes | 135 |
| CTAI-105 | CTAI-118 | yes | yes | 115 |
| CTAI-105 | CTAI-119R | yes | yes | 246 |
| CTAI-105 | CTAI-120 | yes | yes | 30 |
| CTAI-105 | CTAI-121 | yes | yes | 185 |
| CTAI-105 | CTAI-122 | yes | yes | 142 |
| CTAI-105 | CTAI-123 | yes | yes | 71 |
| CTAI-105 | CTAI-125 | yes | yes | 32 |
| CTAI-107 | CTAI-116 | yes | yes | 109 |
| CTAI-107 | CTAI-117 | yes | yes | 135 |
| CTAI-107 | CTAI-118 | yes | yes | 115 |
| CTAI-107 | CTAI-119R | yes | yes | 246 |
| CTAI-107 | CTAI-120 | yes | yes | 30 |
| CTAI-107 | CTAI-121 | yes | yes | 185 |
| CTAI-107 | CTAI-122 | yes | yes | 142 |
| CTAI-107 | CTAI-123 | yes | yes | 71 |
| CTAI-135 | CTAI-131 | yes | yes | 3 |
| CTAI-135 | CTAI-133 | yes | yes | 49 |
| CTAI-135 | CTAI-136 | yes | yes | 41 |
| CTAI-147 | CTAI-149 | yes | yes | 56 |
| CTAI-149 | 2026-12-24_REVIEW-015-F1_the_evidence_report_the_quality_page_and_the_identity_label_say_what_the_graph_holds | yes | yes | 68 |
| CTAI-151 | CTAI-152 | yes | yes | 78 |
| CTAI-174 | CTAI-173 | yes | yes | 60 |
| CTAI-174 | CTAI-176 | yes | no | 72 |
| CTAI-174 | CTAI-180 | yes | yes | 217 |
| CTAI-174 | CTAI-181 | yes | yes | 210 |
| CTAI-174 | CTAI-183R | yes | yes | 187 |
| CTAI-174 | CTAI-186R | yes | yes | 32 |
| CTAI-174 | CTAI-187 | yes | no | 4 |
| CTAI-174 | CTAI-189R | yes | yes | 148 |
| CTAI-174 | CTAI-190R | yes | yes | 112 |
| CTAI-174 | CTAI-191R | yes | yes | 116 |
| CTAI-174 | CTAI-192 | yes | yes | 65 |
| CTAI-174 | CTAI-195 | yes | yes | 34 |
| CTAI-174 | CTAI-196 | yes | yes | 26 |
| CTAI-174 | CTAI-197 | yes | yes | 72 |
| CTAI-174 | 2026-12-25_REVIEW-017-F2_every_work_is_asked_about_for_a_retraction_and_three_records_say_what_is_so | yes | yes | 32 |
| CTAI-174 | 2026-12-25_REVIEW-018-F2_a_held_copys_record_says_which_rule_identified_it_and_two_shared_scripts_keep_a_callers_word | yes | yes | 18 |
| CTAI-174 | 2026-12-25_REVIEW-019-F1_every_work_with_a_confirmed_identifier_is_asked_about_and_five_shared_scripts_refuse_what_they_should | yes | yes | 65 |
| CTAI-176 | CTAI-173 | no | yes | 12 |
| CTAI-176 | CTAI-180 | no | yes | 217 |
| CTAI-176 | CTAI-181 | no | yes | 210 |
| CTAI-176 | CTAI-183R | no | yes | 187 |
| CTAI-176 | CTAI-186R | no | yes | 32 |
| CTAI-176 | CTAI-187 | no | no | 4 |
| CTAI-176 | CTAI-189R | no | yes | 148 |
| CTAI-176 | CTAI-190R | no | yes | 112 |
| CTAI-176 | CTAI-191R | no | yes | 116 |
| CTAI-176 | CTAI-192 | no | yes | 65 |
| CTAI-176 | CTAI-195 | no | yes | 34 |
| CTAI-176 | CTAI-196 | no | yes | 22 |
| CTAI-176 | CTAI-197 | no | yes | 8 |
| CTAI-176 | 2026-12-25_REVIEW-017-F2_every_work_is_asked_about_for_a_retraction_and_three_records_say_what_is_so | no | yes | 32 |
| CTAI-176 | 2026-12-25_REVIEW-018-F2_a_held_copys_record_says_which_rule_identified_it_and_two_shared_scripts_keep_a_callers_word | no | yes | 18 |
| CTAI-176 | 2026-12-25_REVIEW-019-F1_every_work_with_a_confirmed_identifier_is_asked_about_and_five_shared_scripts_refuse_what_they_should | no | yes | 10 |
| CTAI-187 | CTAI-181 | no | yes | 7 |
| CTAI-187 | CTAI-183R | no | yes | 4 |
| CTAI-187 | 2026-12-25_REVIEW-018-F2_a_held_copys_record_says_which_rule_identified_it_and_two_shared_scripts_keep_a_callers_word | no | yes | 4 |

pairs that would have waited: 69; both wrote the graph (the wait was needed): 38, 63.1 h; one or neither did (waited for nothing): 31, 39.9 h
```
