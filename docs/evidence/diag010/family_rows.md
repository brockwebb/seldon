# The family waiting_queue@factory in the record

Point to look for `queue_not_moving`: 0.152 h (factory state/age_watch.json, computed 2026-12-12T09:28:04Z; n = 935 self-cleared episodes of every repository). The task was filed at a point of 0.198 h (n 1017).

## 1. The count's rows, 14 days to 2026-12-13T03:02:24Z

| repository | kind | rows | hours | rows past the queue's point to look | their hours | median h | max h |
|---|---|---|---|---|---|---|---|
| aacps-ai-policy | queue_not_moving | 4 | 0.3 | 1 | 0.2 | 0.140 | 0.17 |
| ai-readiness-kg | queue_not_moving | 8 | 0.2 | 0 | 0.0 | 0.028 | 0.09 |
| arnold | queue_not_moving | 1 | 42.6 | 1 | 42.6 | 42.595 | 42.59 |
| critical-thinking-ai | queue_not_moving | 133 | 13.0 | 9 | 1.9 | 0.097 | 0.30 |
| factory | queue_not_moving | 413 | 85.9 | 136 | 65.0 | 0.105 | 13.93 |
| factory | idle_slot_with_candidates | 22 | 12.8 | 20 | 12.6 | 0.282 | 3.77 |
| hazbrief-mcp | queue_not_moving | 27 | 2.2 | 1 | 0.2 | 0.094 | 0.18 |
| seldon | queue_not_moving | 250 | 45.9 | 33 | 26.4 | 0.100 | 13.10 |
| seldon | idle_slot_with_candidates | 17 | 31.2 | 15 | 31.0 | 0.459 | 14.60 |
| squiddy | queue_not_moving | 97 | 10.1 | 6 | 1.2 | 0.101 | 0.22 |

### factory's rows past the point to look, by who ended them

| kind | ended by | rows | hours |
|---|---|---|---|
| queue_not_moving | dispatcher (by itself) | 134 | 63.9 |
| idle_slot_with_candidates | the tick | 17 | 8.7 |
| idle_slot_with_candidates | a Desktop thread | 2 | 3.7 |
| idle_slot_with_candidates | dispatcher (by itself) | 1 | 0.2 |
| queue_not_moving | a task session (SEL-134) | 1 | 0.9 |
| queue_not_moving | a Desktop thread | 1 | 0.2 |

### Every factory row past the point to look

| kind | start | end | h | ended by | how | waiting (first three) | slots |
|---|---|---|---|---|---|---|---|
| queue_not_moving | 2026-11-29T03:56:25Z | 2026-11-29T04:07:05Z | 0.18 | dispatcher (by itself) | every slot ran a build | FAC-84, FAC-85, FAC-81 | 0 of 1 slot(s) running; cannot launch: FAC-73 (refused dirty_tree as not a candi |
| queue_not_moving | 2026-11-29T04:32:23Z | 2026-11-29T04:43:03Z | 0.18 | dispatcher (by itself) | every slot ran a build | FAC-84, FAC-85, FAC-86 | 0 of 1 slot(s) running; cannot launch: FAC-73 (refused dirty_tree as not a candi |
| queue_not_moving | 2026-11-29T05:11:07Z | 2026-11-29T05:21:39Z | 0.18 | dispatcher (by itself) | every slot ran a build | FAC-85, FAC-86, FAC-87 | 0 of 1 slot(s) running; cannot launch: FAC-73 (refused dirty_tree as not a candi |
| queue_not_moving | 2026-11-29T07:34:46Z | 2026-11-29T07:56:44Z | 0.37 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-90, FAC-92 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T11:55:56Z | 2026-11-29T12:07:46Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-90, FAC-92 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T14:19:46Z | 2026-11-29T14:31:49Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-96, FAC-98 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T14:47:47Z | 2026-11-29T14:59:07Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-98, FAC-89R | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T16:05:48Z | 2026-11-29T16:17:21Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-89R, FAC-91R | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T16:31:51Z | 2026-11-29T16:48:18Z | 0.27 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-89R, FAC-91R | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T16:51:30Z | 2026-11-29T17:02:55Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-91R, FAC-101 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T17:42:30Z | 2026-11-29T18:18:51Z | 0.61 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-101, FAC-102 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T18:27:17Z | 2026-11-29T18:39:12Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-101, FAC-102 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T18:46:23Z | 2026-11-29T18:57:58Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-102, FAC-103 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T19:31:44Z | 2026-11-29T20:01:48Z | 0.50 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-103, FAC-104 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T20:16:35Z | 2026-11-29T20:49:27Z | 0.55 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-104, FAC-105 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T21:02:28Z | 2026-11-29T21:19:46Z | 0.29 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-105, FAC-106 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T21:27:49Z | 2026-11-29T21:39:25Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-106, FAC-107 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T22:01:19Z | 2026-11-29T22:12:22Z | 0.18 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-107, FAC-108 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T22:28:34Z | 2026-11-29T22:39:56Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-108 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T22:58:01Z | 2026-11-29T23:09:21Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-109 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-29T23:22:38Z | 2026-11-29T23:33:49Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-110 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T00:11:54Z | 2026-11-30T00:22:43Z | 0.18 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-111, FAC-113 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T00:32:25Z | 2026-11-30T00:44:10Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-111, FAC-113 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T02:04:43Z | 2026-11-30T02:16:04Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-113, REVIEW-005 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T02:33:01Z | 2026-11-30T02:45:07Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-86, REVIEW-005, FAC-114 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T03:26:28Z | 2026-11-30T03:43:25Z | 0.28 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-115, FAC-116 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T03:49:19Z | 2026-11-30T04:01:10Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-116, FAC-118 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T04:13:22Z | 2026-11-30T04:31:26Z | 0.30 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-118, FAC-119 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T04:44:35Z | 2026-11-30T05:02:23Z | 0.30 | dispatcher (by itself) | every slot ran a build | FAC-86, FAC-118, FAC-119 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T06:14:25Z | 2026-11-30T06:25:51Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-118, FAC-120, REVIEW-006 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T07:28:54Z | 2026-11-30T07:41:49Z | 0.21 | dispatcher (by itself) | every slot ran a build | FAC-118, FAC-124, FAC-122R | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T07:54:29Z | 2026-11-30T08:06:47Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-118, FAC-124, FAC-122R | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T08:14:49Z | 2026-11-30T08:27:01Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-118, FAC-122R, FAC-126 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T08:59:00Z | 2026-11-30T09:11:54Z | 0.21 | dispatcher (by itself) | every slot ran a build | FAC-118, FAC-126, FAC-127 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T09:37:17Z | 2026-11-30T10:01:01Z | 0.40 | dispatcher (by itself) | every slot ran a build | FAC-118, FAC-127, FAC-128 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T11:53:41Z | 2026-11-30T12:06:31Z | 0.21 | dispatcher (by itself) | every slot ran a build | FAC-118, FAC-128, FAC-131 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T15:06:25Z | 2026-11-30T15:17:48Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-128, FAC-131, FAC-129 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T15:24:47Z | 2026-11-30T15:36:30Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-131, FAC-129, FAC-130 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T16:10:17Z | 2026-11-30T16:22:27Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-131, FAC-130, FAC-133 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T16:49:25Z | 2026-11-30T17:01:09Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-131, FAC-133, FAC-134 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T17:17:21Z | 2026-11-30T17:28:37Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-133, FAC-134, FAC-135 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T19:23:07Z | 2026-11-30T19:34:48Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-134, FAC-135, FAC-136 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T22:08:14Z | 2026-11-30T22:20:05Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-136, FAC-137, FAC-138 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T22:51:13Z | 2026-11-30T23:03:02Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-137, FAC-138, FAC-139 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-11-30T23:29:34Z | 2026-11-30T23:41:12Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-138, FAC-139, FAC-140 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-01T00:17:50Z | 2026-12-01T00:29:15Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-139, FAC-140, REVIEW-007 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-01T00:41:20Z | 2026-12-01T00:53:33Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-139, FAC-140, FAC-141 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-01T08:18:33Z | 2026-12-01T08:34:58Z | 0.27 | dispatcher (by itself) | every slot ran a build | FAC-142, FAC-132R, FAC-144 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-01T08:44:42Z | 2026-12-01T08:55:55Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-132R, FAC-144, FAC-145 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-01T10:49:43Z | 2026-12-01T11:51:57Z | 0.62 | dispatcher (by itself) | the waiting work left the queue | FAC-150, FAC-149, FAC-153 | 0 of 2 slot(s) running; cannot launch: FAC-140R (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-01T13:19:56Z | 2026-12-01T13:40:03Z | 0.34 | dispatcher (by itself) | a build finished | FAC-153, FAC-154, FAC-151 | 1 of 2 slot(s) running; cannot launch: FAC-155 (refused governing_unverified as  |
| queue_not_moving | 2026-12-01T14:59:32Z | 2026-12-01T15:12:33Z | 0.22 | dispatcher (by itself) | a build launched | FAC-154, REVIEW-008, FAC-156 | 1 of 2 slot(s) running; cannot launch: FAC-155 (refused governing_unverified as  |
| queue_not_moving | 2026-12-01T15:12:33Z | 2026-12-01T15:42:11Z | 0.49 | dispatcher (by itself) | a build finished | FAC-154, REVIEW-008, FAC-156 | 1 of 2 slot(s) running; cannot launch: FAC-155 (refused governing_unverified as  |
| queue_not_moving | 2026-12-01T15:47:32Z | 2026-12-01T16:07:01Z | 0.33 | dispatcher (by itself) | a build finished | REVIEW-008, FAC-156, FAC-157 | 1 of 2 slot(s) running; cannot launch: FAC-155 (refused governing_unverified as  |
| queue_not_moving | 2026-12-01T18:48:45Z | 2026-12-01T20:51:51Z | 1.58 | dispatcher (by itself) | every slot ran a build | FAC-159, FAC-164, FAC-165 | 1 of 2 slot(s) running; 0.475 h with no pass not counted |
| queue_not_moving | 2026-12-01T21:24:02Z | 2026-12-01T23:12:17Z | 1.80 | dispatcher (by itself) | every slot ran a build | FAC-164, FAC-165, FAC-166 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-01T23:39:50Z | 2026-12-02T00:08:21Z | 0.47 | dispatcher (by itself) | a build finished | FAC-166, FAC-167, FAC-160 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-02T00:15:00Z | 2026-12-02T00:56:19Z | 0.69 | dispatcher (by itself) | a build finished | FAC-166, FAC-167, FAC-163 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-02T01:01:30Z | 2026-12-02T01:49:13Z | 0.80 | dispatcher (by itself) | the waiting work left the queue | FAC-166, FAC-167, 4b8d16c6 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-02T02:29:57Z | 2026-12-02T03:19:25Z | 0.82 | dispatcher (by itself) | a build finished | FAC-172, FAC-173, DIAG-001 | 1 of 2 slot(s) running; cannot launch: FAC-168 (refused dirty_tree as not a cand |
| queue_not_moving | 2026-12-02T04:24:56Z | 2026-12-02T04:36:59Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-172, FAC-173, DIAG-001 | 1 of 2 slot(s) running; cannot launch: FAC-168 (refused dirty_tree as not a cand |
| queue_not_moving | 2026-12-02T04:42:00Z | 2026-12-02T04:53:17Z | 0.19 | dispatcher (by itself) | a build finished | FAC-172, FAC-173, DIAG-001 | 1 of 2 slot(s) running; cannot launch: FAC-168 (refused dirty_tree as not a cand |
| queue_not_moving | 2026-12-02T06:15:06Z | 2026-12-02T06:24:30Z | 0.16 | dispatcher (by itself) | every slot ran a build | FAC-172, FAC-173, DIAG-001 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-02T07:03:29Z | 2026-12-02T07:36:18Z | 0.55 | dispatcher (by itself) | the waiting work left the queue | 077d11bd, FAC-181 | 0 of 2 slot(s) running; cannot launch: FAC-174 (refused dirty_tree as not a cand |
| idle_slot_with_candidates | 2026-12-02T07:07:21Z | 2026-12-02T07:36:18Z | 0.48 | the tick | premise_waiting 3 | 0 candidate(s) | 3 passes; slots 1; first holder 214e4656 (FAC-173) |
| queue_not_moving | 2026-12-02T07:45:35Z | 2026-12-02T11:42:32Z | 3.15 | dispatcher (by itself) | a build launched | FAC-182, DIAG-003 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| idle_slot_with_candidates | 2026-12-02T07:48:17Z | 2026-12-02T11:41:59Z | 3.09 | a Desktop thread | premise_waiting 26 | 0 candidate(s) | 26 passes; slots 1; first holder 214e4656 (FAC-173); 0.803 h with no pass not co |
| queue_not_moving | 2026-12-02T11:42:32Z | 2026-12-02T12:11:03Z | 0.47 | dispatcher (by itself) | a build finished | FAC-182, DIAG-003 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T12:17:00Z | 2026-12-02T12:40:44Z | 0.40 | dispatcher (by itself) | a build finished | FAC-182, DIAG-003, FAC-183 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T12:40:44Z | 2026-12-02T12:50:46Z | 0.17 | dispatcher (by itself) | a build launched | FAC-182, DIAG-003, FAC-183 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T12:50:46Z | 2026-12-02T13:07:16Z | 0.28 | dispatcher (by itself) | a build finished | FAC-182, DIAG-003, FAC-183 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T13:07:16Z | 2026-12-02T13:32:03Z | 0.41 | dispatcher (by itself) | a build launched | FAC-182, DIAG-003, FAC-183 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T14:09:36Z | 2026-12-02T14:27:15Z | 0.29 | dispatcher (by itself) | every slot ran a build | DIAG-004 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T14:49:38Z | 2026-12-02T15:02:51Z | 0.22 | dispatcher (by itself) | a build finished | DIAG-003, FAC-185, FAC-186 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T17:33:51Z | 2026-12-02T18:02:16Z | 0.47 | dispatcher (by itself) | a build launched | FAC-185, FAC-186, FAC-187 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T18:02:16Z | 2026-12-02T18:29:33Z | 0.46 | dispatcher (by itself) | a build finished | FAC-185, FAC-186, FAC-187 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T18:36:18Z | 2026-12-02T18:48:07Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-186, FAC-187, FAC-190 | 1 of 2 slot(s) running; cannot launch: 077d11bd (refused dirty_tree as not a can |
| queue_not_moving | 2026-12-02T19:34:19Z | 2026-12-02T21:50:14Z | 0.60 | dispatcher (by itself) | a build finished | FAC-190, FAC-191, FAC-192 | 1 of 2 slot(s) running; 1.667 h with no pass not counted |
| queue_not_moving | 2026-12-02T21:54:09Z | 2026-12-02T22:29:08Z | 0.58 | dispatcher (by itself) | a build finished | FAC-190, FAC-191, FAC-192 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-02T23:36:59Z | 2026-12-02T23:46:33Z | 0.16 | dispatcher (by itself) | a build finished | FAC-192, FAC-193, FAC-194 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T00:14:43Z | 2026-12-03T01:26:15Z | 1.19 | dispatcher (by itself) | a build finished | FAC-194, FAC-195, FAC-196 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T01:32:00Z | 2026-12-03T02:22:52Z | 0.85 | dispatcher (by itself) | a build finished | FAC-195, FAC-196, REVIEW-011 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T02:22:52Z | 2026-12-03T02:36:12Z | 0.22 | dispatcher (by itself) | a build launched | FAC-196, REVIEW-011, FAC-197 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T02:36:12Z | 2026-12-03T03:22:07Z | 0.77 | dispatcher (by itself) | a build finished | FAC-196, REVIEW-011, FAC-197 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T04:02:51Z | 2026-12-03T04:18:31Z | 0.26 | dispatcher (by itself) | a build finished | DIAG-005, DIAG-006, FAC-200 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T04:33:13Z | 2026-12-03T04:43:47Z | 0.18 | dispatcher (by itself) | a build launched | DIAG-006, FAC-200, FAC-201 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T04:43:47Z | 2026-12-03T05:04:05Z | 0.34 | dispatcher (by itself) | a build finished | DIAG-006, FAC-200, FAC-201 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T05:04:05Z | 2026-12-03T05:17:35Z | 0.23 | dispatcher (by itself) | a build launched | FAC-200, FAC-201, FAC-202 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T05:17:35Z | 2026-12-03T05:47:04Z | 0.49 | dispatcher (by itself) | a build finished | FAC-200, FAC-201, FAC-202 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T05:54:13Z | 2026-12-03T06:20:24Z | 0.44 | dispatcher (by itself) | a build finished | FAC-201, FAC-202, FAC-203 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T08:25:34Z | 2026-12-03T08:55:03Z | 0.49 | dispatcher (by itself) | a build finished | FAC-203, FAC-205, FAC-207 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T09:22:01Z | 2026-12-03T10:00:34Z | 0.64 | dispatcher (by itself) | a build finished | FAC-207, FAC-209, FAC-211 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-03T10:00:34Z | 2026-12-03T10:15:08Z | 0.24 | dispatcher (by itself) | the waiting work left the queue | FAC-207, FAC-209, FAC-211 | 0 of 2 slot(s) running |
| queue_not_moving | 2026-12-04T02:56:19Z | 2026-12-04T03:11:00Z | 0.24 | dispatcher (by itself) | a build finished | FAC-239 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-04T05:27:53Z | 2026-12-04T05:53:37Z | 0.43 | dispatcher (by itself) | a build finished | FAC-251, FAC-253 | 1 of 2 slot(s) running |
| idle_slot_with_candidates | 2026-12-04T06:16:14Z | 2026-12-04T06:29:10Z | 0.22 | the tick | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T06:49:46Z | 2026-12-04T07:01:28Z | 0.20 | the tick | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T07:07:05Z | 2026-12-04T07:21:06Z | 0.23 | the tick | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T08:15:53Z | 2026-12-04T08:27:16Z | 0.19 | the tick | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T08:51:20Z | 2026-12-04T09:03:58Z | 0.21 | the tick | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T09:16:03Z | 2026-12-04T09:33:31Z | 0.29 | the tick | waits_on_unsatisfied 4 | 2 candidate(s) | 2 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T10:27:46Z | 2026-12-04T10:40:04Z | 0.20 | the tick | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| queue_not_moving | 2026-12-04T11:50:13Z | 2026-12-04T12:27:06Z | 0.61 | dispatcher (by itself) | a build finished | FAC-260 | 1 of 2 slot(s) running |
| idle_slot_with_candidates | 2026-12-04T13:18:51Z | 2026-12-04T13:35:51Z | 0.28 | the tick | waits_on_unsatisfied 4 | 2 candidate(s) | 2 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T14:01:35Z | 2026-12-04T14:20:01Z | 0.31 | the tick | waits_on_unsatisfied 4 | 2 candidate(s) | 2 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T14:32:31Z | 2026-12-04T14:43:57Z | 0.19 | dispatcher (by itself) | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| queue_not_moving | 2026-12-04T14:34:11Z | 2026-12-04T15:28:46Z | 0.91 | a task session (SEL-134) | a build finished | FAC-262 | 1 of 2 slot(s) running |
| idle_slot_with_candidates | 2026-12-04T16:09:15Z | 2026-12-04T16:27:52Z | 0.31 | the tick | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T16:58:43Z | 2026-12-04T18:26:29Z | 1.01 | the tick | waits_on_unsatisfied 16 | 2 candidate(s) | 8 passes; slots 1; first holder ; 0.451 h with no pass not counted |
| idle_slot_with_candidates | 2026-12-04T18:37:10Z | 2026-12-04T18:52:00Z | 0.25 | the tick | waits_on_unsatisfied 2 | 2 candidate(s) | 1 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T19:28:39Z | 2026-12-04T19:47:01Z | 0.31 | the tick | waits_on_unsatisfied 4 | 2 candidate(s) | 2 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T19:52:32Z | 2026-12-04T20:09:27Z | 0.28 | the tick | waits_on_unsatisfied 4 | 2 candidate(s) | 2 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-04T20:21:39Z | 2026-12-05T00:07:48Z | 3.77 | the tick | waits_on_unsatisfied 85 | 3 candidate(s) | 39 passes; slots 1; first holder  |
| idle_slot_with_candidates | 2026-12-05T01:33:58Z | 2026-12-05T02:08:33Z | 0.58 | a Desktop thread | waits_on_unsatisfied 4 | 3 candidate(s) | 2 passes; slots 1; first holder  |
| queue_not_moving | 2026-12-05T06:00:53Z | 2026-12-05T06:12:30Z | 0.19 | dispatcher (by itself) | a build launched | FAC-274 | 1 of 2 slot(s) running; cannot launch: REVIEW-016 (refused dirty_tree as not a c |
| queue_not_moving | 2026-12-05T07:07:05Z | 2026-12-05T07:16:17Z | 0.15 | dispatcher (by itself) | a build finished | FAC-276 | 1 of 2 slot(s) running |
| idle_slot_with_candidates | 2026-12-05T12:10:40Z | 2026-12-05T12:22:10Z | 0.19 | the tick | waits_on_unsatisfied 1 | 1 candidate(s) | 1 passes; slots 1; first holder  |
| queue_not_moving | 2026-12-05T20:26:13Z | 2026-12-05T20:42:49Z | 0.28 | dispatcher (by itself) | every slot ran a build | FAC-293, FAC-294, FAC-295 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-05T21:27:31Z | 2026-12-05T21:59:49Z | 0.54 | dispatcher (by itself) | a build finished | FAC-304 | 1 of 2 slot(s) running |
| queue_not_moving | 2026-12-05T22:46:22Z | 2026-12-05T22:59:36Z | 0.22 | dispatcher (by itself) | every slot ran a build | FAC-296, FAC-306 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-06T00:02:03Z | 2026-12-06T00:15:48Z | 0.23 | dispatcher (by itself) | every slot ran a build | FAC-306, FAC-308, FAC-298 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-06T13:11:33Z | 2026-12-06T13:23:40Z | 0.20 | a Desktop thread | every slot ran a build | FAC-311, FAC-314, FAC-310 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-06T13:57:10Z | 2026-12-06T14:11:47Z | 0.24 | dispatcher (by itself) | every slot ran a build | FAC-311, FAC-314 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-06T17:52:56Z | 2026-12-08T22:50:29Z | 0.40 | dispatcher (by itself) | the waiting work left the queue | FAC-308 | 0 of 1 slot(s) running; 2.383 h with no pass not counted; 49.921 h under its own |
| queue_not_moving | 2026-12-09T01:07:26Z | 2026-12-09T01:22:15Z | 0.25 | dispatcher (by itself) | every slot ran a build | FAC-328, DIAG-020, FAC-325 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T01:59:39Z | 2026-12-09T02:25:30Z | 0.43 | dispatcher (by itself) | every slot ran a build | FAC-328, DIAG-020, FAC-329 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T04:40:57Z | 2026-12-09T05:05:58Z | 0.42 | dispatcher (by itself) | every slot ran a build | FAC-328, DIAG-020, FAC-329 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T06:24:39Z | 2026-12-09T07:01:24Z | 0.61 | dispatcher (by itself) | every slot ran a build | FAC-328, DIAG-020, FAC-329 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T08:07:50Z | 2026-12-09T08:34:21Z | 0.44 | dispatcher (by itself) | every slot ran a build | FAC-328, DIAG-020, FAC-329 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T10:56:01Z | 2026-12-09T11:48:01Z | 0.43 | dispatcher (by itself) | every slot ran a build | FAC-328, DIAG-020, FAC-329 | 0 of 1 slot(s) running; 0.432 h with no pass not counted |
| queue_not_moving | 2026-12-09T13:05:42Z | 2026-12-09T14:34:24Z | 1.18 | dispatcher (by itself) | every slot ran a build | FAC-329, FAC-330, FAC-331 | 0 of 1 slot(s) running; 0.303 h with no pass not counted |
| queue_not_moving | 2026-12-09T16:20:46Z | 2026-12-09T16:33:03Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-334, FAC-335, FAC-336 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T16:46:49Z | 2026-12-09T16:59:34Z | 0.21 | dispatcher (by itself) | every slot ran a build | FAC-335, FAC-336, FAC-337 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T17:58:58Z | 2026-12-09T18:10:24Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-342, FAC-341, DIAG-021 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T20:13:39Z | 2026-12-09T20:49:06Z | 0.28 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-347, FAC-349 | 0 of 1 slot(s) running; 0.308 h with no pass not counted |
| queue_not_moving | 2026-12-09T21:34:27Z | 2026-12-09T21:47:20Z | 0.21 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-351 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T22:09:44Z | 2026-12-09T22:21:22Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-352 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-09T23:07:55Z | 2026-12-09T23:35:04Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-355 | 0 of 1 slot(s) running; 0.253 h with no pass not counted |
| queue_not_moving | 2026-12-10T00:00:51Z | 2026-12-10T00:25:05Z | 0.40 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-355 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T00:42:56Z | 2026-12-10T00:54:40Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-355 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T01:11:50Z | 2026-12-10T01:29:13Z | 0.29 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-356 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T01:48:02Z | 2026-12-10T02:05:30Z | 0.29 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-357 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T02:12:39Z | 2026-12-10T02:24:00Z | 0.19 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-358 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T02:39:42Z | 2026-12-10T02:52:52Z | 0.22 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-363 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T04:18:23Z | 2026-12-10T04:35:19Z | 0.28 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-363 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T05:04:07Z | 2026-12-10T05:32:16Z | 0.47 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-363 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T06:47:54Z | 2026-12-10T07:26:33Z | 0.35 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-364 | 0 of 1 slot(s) running; 0.298 h with no pass not counted |
| queue_not_moving | 2026-12-10T08:01:10Z | 2026-12-10T08:29:49Z | 0.48 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-368 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T09:25:59Z | 2026-12-10T09:47:12Z | 0.35 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, DIAG-022 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T10:37:51Z | 2026-12-10T11:01:40Z | 0.40 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-372 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-10T11:33:10Z | 2026-12-11T22:32:20Z | 0.17 | dispatcher (by itself) | every slot ran a build | FAC-341, FAC-349, FAC-373 | 0 of 1 slot(s) running; 2.137 h with no pass not counted; 32.679 h under its own |
| queue_not_moving | 2026-12-11T23:33:34Z | 2026-12-11T23:45:19Z | 0.20 | dispatcher (by itself) | every slot ran a build | FAC-349, DIAG-023, FAC-376 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-12T08:25:27Z | 2026-12-12T22:21:18Z | 13.93 | dispatcher (by itself) | every slot ran a build | FAC-349, FAC-389, FAC-390 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-12T23:14:56Z | 2026-12-12T23:38:03Z | 0.39 | dispatcher (by itself) | every slot ran a build | FAC-349, FAC-391, DIAG-025 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-12T23:52:52Z | 2026-12-13T00:02:04Z | 0.15 | dispatcher (by itself) | every slot ran a build | FAC-349, FAC-391, DIAG-025 | 0 of 1 slot(s) running |
| queue_not_moving | 2026-12-13T00:35:07Z | 2026-12-13T02:47:39Z | 1.38 | dispatcher (by itself) | every slot ran a build | FAC-349, DIAG-025, DIAG-026 | 0 of 1 slot(s) running; 0.828 h with no pass not counted |

## 2. The watch's raises of the family in factory (factory state/tick.json), all the record holds

| category | episode start | raised at | raise minus start, h |
|---|---|---|---|
| idle_slot:exclusive | 2026-12-02T22:16:34Z | 2026-12-02T22:54:21Z | 0.63 |
| idle_slot:exclusive | 2026-12-03T01:37:25Z | 2026-12-03T02:11:50Z | 0.57 |
| idle_slot:exclusive | 2026-12-03T02:41:26Z | 2026-12-03T03:22:07Z | 0.68 |
| idle_slot:exclusive | 2026-12-03T06:11:04Z | 2026-12-03T06:49:18Z | 0.64 |
| idle_slot:overlap | 2026-12-03T01:37:25Z | 2026-12-03T02:05:15Z | 0.46 |
| idle_slot:overlap | 2026-12-03T01:37:25Z | 2026-12-03T02:05:15Z | 0.46 |
| idle_slot:overlap | 2026-12-03T02:41:26Z | 2026-12-03T03:14:26Z | 0.55 |
| idle_slot:overlap | 2026-12-03T05:11:09Z | 2026-12-03T05:44:19Z | 0.55 |
| idle_slot:overlap | 2026-12-03T06:11:04Z | 2026-12-03T06:42:23Z | 0.52 |
| idle_slot:unnamed | 2026-12-05T18:00:17Z | 2026-12-05T18:18:35Z | 0.30 |
| idle_slot:waits_on_unsatisfied | 2026-12-04T08:45:50Z | 2026-12-04T09:26:23Z | 0.68 |
| queue_not_moving | 2026-12-03T00:14:43Z | 2026-12-03T00:58:19Z | 0.73 |
| queue_not_moving | 2026-12-03T01:32:00Z | 2026-12-03T02:18:28Z | 0.77 |
| queue_not_moving | 2026-12-04T07:23:00Z | 2026-12-04T08:05:22Z | 0.71 |
| queue_not_moving | 2026-12-04T11:50:13Z | 2026-12-04T12:06:10Z | 0.27 |
| queue_not_moving | 2026-12-04T14:34:11Z | 2026-12-04T14:47:39Z | 0.22 |
| queue_not_moving | 2026-12-05T21:27:32Z | 2026-12-05T21:37:09Z | 0.16 |
| queue_not_moving | 2026-12-06T03:29:54Z | 2026-12-06T10:28:35Z | 6.98 |
| queue_not_moving | 2026-12-06T13:57:11Z | 2026-12-06T14:05:49Z | 0.14 |
| queue_not_moving | 2026-12-06T17:52:59Z | 2026-12-06T18:18:58Z | 0.43 |
| queue_not_moving | 2026-12-08T22:50:29Z | 2026-12-08T23:12:19Z | 0.36 |
| queue_not_moving | 2026-12-09T01:59:40Z | 2026-12-09T02:13:34Z | 0.23 |
| queue_not_moving | 2026-12-09T04:40:58Z | 2026-12-09T05:01:36Z | 0.34 |
| queue_not_moving | 2026-12-09T06:24:41Z | 2026-12-09T06:40:48Z | 0.27 |
| queue_not_moving | 2026-12-09T10:56:04Z | 2026-12-09T11:45:48Z | 0.83 |
| queue_not_moving | 2026-12-09T13:05:43Z | 2026-12-09T13:19:59Z | 0.24 |
| queue_not_moving | 2026-12-09T23:07:57Z | 2026-12-09T23:22:37Z | 0.24 |
| queue_not_moving | 2026-12-10T00:00:53Z | 2026-12-10T00:18:46Z | 0.30 |
| queue_not_moving | 2026-12-10T01:11:51Z | 2026-12-10T01:26:07Z | 0.24 |
| queue_not_moving | 2026-12-10T01:48:03Z | 2026-12-10T02:01:50Z | 0.23 |
| queue_not_moving | 2026-12-10T04:18:24Z | 2026-12-10T04:34:36Z | 0.27 |
| queue_not_moving | 2026-12-10T05:04:08Z | 2026-12-10T05:19:30Z | 0.26 |
| queue_not_moving | 2026-12-10T06:47:56Z | 2026-12-10T07:02:28Z | 0.24 |
| queue_not_moving | 2026-12-10T08:01:10Z | 2026-12-10T08:13:20Z | 0.20 |
| queue_not_moving | 2026-12-10T09:26:01Z | 2026-12-10T09:36:23Z | 0.17 |
| queue_not_moving | 2026-12-10T10:37:52Z | 2026-12-10T10:50:42Z | 0.21 |
| queue_not_moving | 2026-12-10T11:33:11Z | 2026-12-11T22:23:50Z | 34.84 |
| queue_not_moving | 2026-12-12T08:25:28Z | 2026-12-12T08:42:25Z | 0.28 |
| queue_not_moving | 2026-12-12T23:14:56Z | 2026-12-12T23:34:49Z | 0.33 |
| queue_not_moving | 2026-12-13T00:35:07Z | 2026-12-13T01:28:36Z | 0.89 |

## 3. The spans a person or a Desktop thread ended (factory state/age_watch.json repeat_spans), factory

| category | start | end | h |
|---|---|---|---|
| idle_slot:premise_waiting | 2026-12-02T07:48:17Z | 2026-12-02T11:41:59Z | 3.90 |
| idle_slot:waits_on_unsatisfied | 2026-12-04T10:52:20Z | 2026-12-04T10:58:10Z | 0.10 |
| idle_slot:waits_on_unsatisfied | 2026-12-05T01:33:58Z | 2026-12-05T02:08:33Z | 0.58 |
| queue_not_moving | 2026-12-06T03:00:07Z | 2026-12-06T10:28:10Z | 7.47 |
| queue_not_moving | 2026-12-06T13:11:33Z | 2026-12-06T13:23:40Z | 0.20 |

## 4. Merged as age_watch.family_events merges them, from 2026-12-11T23:33:34Z

3 raises and 0 hand-ended spans ending at or after 2026-12-11T23:33:34Z make 3 events (overlapping spans are one).

| # | start | end | h | made of |
|---|---|---|---|---|
| 1 | 2026-12-12T08:25:28Z | 2026-12-12T08:42:25Z | 0.28 | raise queue_not_moving |
| 2 | 2026-12-12T23:14:56Z | 2026-12-12T23:34:49Z | 0.33 | raise queue_not_moving |
| 3 | 2026-12-13T00:35:07Z | 2026-12-13T01:28:36Z | 0.89 | raise queue_not_moving |
