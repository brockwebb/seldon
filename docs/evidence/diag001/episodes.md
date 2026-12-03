## 1. Every idle-slot interval of factory in the 14-day count, beside what the record shows ended it

| # | start (Z) | end (Z) | hours | top reasons (count) | count's `ended_by` | asleep (h) | what the record shows between the last idle pass and the end |
|---:|---|---|---:|---|---|---:|---|
| 1 | 12-01T10:19 | 12-01T10:25 | 0.09 | exclusive_waits 4, source_file_missing 1, exclusive 1 | dispatcher (by itself) | 0.00 | 10:24 FAC-146 finished (merged); 10:26 REVIEW-007 launched |
| 2 | 12-01T13:28 | 12-01T13:44 | 0.27 | exclusive_waits 6, exclusive 6, governing_unverified 2 | dispatcher (by itself) | 0.00 | 13:40 FAC-149 finished (merged); 13:44 FAC-151 launched |
| 3 | 12-01T15:24 | 12-01T15:46 | 0.37 | exclusive 6, governing_unverified 3, overlap 3 | dispatcher (by itself) | 0.00 | 15:42 FAC-153 finished (merged); 15:47 FAC-154 launched |
| 4 | 12-01T16:00 | 12-01T16:11 | 0.19 | exclusive 3, governing_unverified 1, exclusive_waits 1 | the tick | 0.00 | 16:07 FAC-154 finished (merged); 16:13 REVIEW-008 launched |
| 5 | 12-01T18:53 | 12-01T20:50 | 1.94 | exclusive 69, exclusive_waits 30 | a Desktop thread | 0.46 | 20:48 FAC-158 set superseded by desktop; 20:49 FAC-166 set to precede FAC-161 by desktop; 20:49 FAC-163 set to precede FAC-161 by desktop; 20:49 FAC-165 set to precede FAC-161 by desktop; 20:49 FAC-164 set to precede FAC-161 by desktop; 20:49 FAC-161 set to precede FAC-162 by desktop; 20:51 FAC-159 launched |
| 6 | 12-01T22:59 | 12-01T23:11 | 0.20 | overlap 6 | the tick | 0.00 | 23:06 FAC-164 set to precede FAC-160 by desktop; 23:06 FAC-164 set to precede FAC-163 by desktop; 23:06 FAC-165 set to precede FAC-160 by desktop; 23:06 FAC-165 set to precede FAC-163 by desktop; 23:12 FAC-164 launched |
| 7 | 12-01T23:40 | 12-02T00:13 | 0.54 | overlap 22, exclusive_waits 1 | the tick | 0.00 | 00:08 FAC-157 finished (merged); 00:15 FAC-160 launched |
| 8 | 12-02T00:25 | 12-02T01:00 | 0.57 | overlap 24, exclusive 12, exclusive_waits 6 | the decision register | 0.00 | 00:56 FAC-160 finished (merged); 01:01 FAC-163 launched |
| 9 | 12-02T01:06 | 12-02T02:28 | 1.36 | exclusive 41, overlap 33, exclusive_waits 11 | the decision register | 0.00 | 02:23 FAC-163 finished (merged); 02:29 FAC-166 launched |
| 10 | 12-02T02:35 | 12-02T03:08 | 0.55 | exclusive 28, overlap 8, exclusive_waits 4 | the tick | 0.00 | nothing but check-ins and the dispatcher’s own records |
| 11 | 12-02T03:13 | 12-02T03:24 | 0.18 | exclusive 7, overlap 2, exclusive_waits 1 | the tick | 0.00 | 03:19 FAC-166 finished (merged); 03:26 FAC-161 launched |
| 12 | 12-02T04:42 | 12-02T04:53 | 0.19 | exclusive 8, exclusive_waits 1 | the tick | 0.00 | 04:53 fac finished (merged); 04:53 FAC-167 set superseded by human; 04:54 REVIEW-009 launched |
| 13 | 12-02T07:07 | 12-02T11:41 | 4.58 | premise_waiting 29, dirty_tree 12 | a Desktop thread | 0.95 | 11:39 FAC-173 set withdrawn by desktop; 11:42 DIAG-001 launched |
| 14 | 12-02T11:47 | 12-02T12:15 | 0.47 | exclusive 30, exclusive_waits 20, overlap 15 | dispatcher (by itself) | 0.00 | 12:11 DIAG-001 finished (merged); 12:17 FAC-174 launched |
| 15 | 12-02T12:56 | 12-02T13:30 | 0.58 | exclusive 20, overlap 10, exclusive_waits 4 | dispatcher (by itself) | 0.00 | 13:32 DIAG-002 launched |
| 16 | 12-02T14:32 | 12-02T14:48 | 0.28 | overlap 3 | dispatcher (by itself) | 0.00 | 14:47 DIAG-004 finished (merged); 14:49 FAC-178 launched |
| 17 | 12-02T14:54 | 12-02T15:05 | 0.18 | exclusive 8, overlap 2, exclusive_waits 2 | dispatcher (by itself) | 0.00 | 15:02 FAC-178 finished (merged); 15:06 FAC-179 launched |
| 18 | 12-02T17:44 | 12-02T18:01 | 0.28 | overlap 8, exclusive_waits 5 | dispatcher (by itself) | 0.00 | 18:02 DIAG-003 launched |
| 19 | 12-02T18:07 | 12-02T18:34 | 0.46 | overlap 16, exclusive_waits 12 | dispatcher (by itself) | 0.00 | 18:29 DIAG-003 finished (merged); 18:36 FAC-185 launched |
| 20 | 12-02T19:51 | 12-02T21:25 | 1.57 | exclusive_waits 3, exclusive 2 | the tick | 1.38 | nothing but check-ins and the dispatcher’s own records |
| 21 | 12-02T22:16 | 12-02T22:29 | 0.21 | exclusive_waits 3, exclusive 3 | the tick | 0.00 | 22:29 FAC-189 finished (released_unfinished); 22:30 FAC-190 launched |
| 22 | 12-03T00:39 | 12-03T01:00 | 0.35 | overlap 6, exclusive_waits 2, exclusive 2 | the tick | 0.00 | nothing but check-ins and the dispatcher’s own records |
| 23 | 12-03T01:23 | 12-03T01:30 | 0.11 | overlap 3, exclusive 2, exclusive_waits 1 | the decision register | 0.00 | 01:26 FAC-193 finished (merged); 01:32 FAC-194 launched |
| 24 | 12-03T01:37 | 12-03T02:35 | 0.96 | overlap 26, exclusive 19, exclusive_waits 9 | dispatcher (by itself) | 0.00 | 02:36 FAC-195 launched |
| 25 | 12-03T02:41 | 12-03T03:24 | 0.71 | exclusive 28, overlap 14, exclusive_waits 7 | the decision register | 0.00 | 03:22 FAC-195 finished (merged); 03:25 FAC-196 launched |

## 2. How long factory's build sessions run (launch to finish, since 2026-12-01T10:00Z)

- build sessions finished: 59; median 0.44 h, p80 0.73 h, longest 7.42 h
- sessions longer than the point to look for `idle_slot:exclusive` (0.551 h): 19 of 59 (32%)

## 3. The Exclusive mark in factory's task files dated 2026-12-01 to 2026-12-03 (addenda, RESULTs and filings apart)

| kind of task | Exclusive: yes | Exclusive: no | no mark |
|---|---:|---:|---:|
| DIAG | 0 | 7 | 0 |
| REVIEW | 5 | 0 | 0 |
| build or page task | 16 | 46 | 2 |
| check-in (OODA, lane) | 80 | 0 | 0 |

Build or page tasks marked `Exclusive: yes`: FAC-132R, FAC-140R, FAC-141, FAC-142, FAC-147, FAC-148, FAC-151, FAC-152, FAC-161, FAC-162, FAC-176, FAC-177, FAC-179, FAC-190, FAC-191, FAC-192
