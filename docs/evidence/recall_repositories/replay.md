# SEL-370: the search before and after the shared list, replayed

Made 2026-12-30 by `replay.py`, `tabulate.py` and `make_table.py` here; `replay.json` and `replay_control.json` hold every
list. Nothing was written to any store. "Before" is commit `e24bf0f6`'s own code on each project's own settings. "After" adds
factory, seldon and squiddy. Each task is searched against what had landed when it was registered.
Squiddy's served arm is off on both sides: its index cannot be put back to a past day.

## 1. The question that missed the built loop

FAC-735 did not ask one question twice. Its log holds three wordings, one per place, all through `seldon recall --query`. So
each was asked from each place. The built loop is factory's F-047 and FAC-61. A number is its place in the list.

| Wording first asked from | from icsp_notebook, before / after | from squiddy, before / after | from factory, before |
|---|---|---|---|
| factory: "estimates compared with actuals of token cost over time to improve estimates" | no / **1, 2** | no / **1, 2** | 1, 2 |
| icsp_notebook: "predicted against actual cost of model calls feeds back into the estimate" | no / no | no / no | **no** |
| squiddy: "after a paid step predicted against actual is written where the next estimate reads it" | no / no | no / no | **no** |

- **The question that finds the loop in factory now finds it from both places, at the same rank.** The prediction holds.
- **The other two wordings do not find it, in factory either.** Those misses are the words', not the list's (`seldon recall`; see the loss below for registration).
- The search at registration, given the same words as a task's title: factory's wording lists the loop first from both
  (F-047; F-047 and FAC-61 from squiddy). The other two do not list it.
- **One loss:** asked in factory itself as a task's title, squiddy's wording listed the loop fifth of eight before. Now it does not: records
  of seldon and squiddy that share more words take its place.

## 2. The last 20 registered tasks

"Used" is a hit the task's own `Recall used:` line named. "Chance" is how many used hits a random drop of the same size from
the same lists would lose.

| Project | Hits before | After | In | Out | Used, of the hits before | Used, lost | Chance |
|---|---|---|---|---|---|---|---|
| icsp_notebook | 113 | 147 | 35 | 1 | 49 | 1 | 1.0 |
| squiddy (with the list its filing asks for) | 160 | 160 | 65 | 65 | 5 | 0 | 2.0 |
| critical-thinking-ai | 76 | 159 | 106 | 23 | 15 | 1 | 3.6 |
| **the three** | 349 | 466 | 206 | 89 | 69 | **2** | **6.6** |
| factory (control) | 144 | 160 | 47 | 31 | 27 | 0 | 4.0 |
| seldon (control) | 160 | 160 | 59 | 59 | 13 | 0 | 5.8 |

- **Not refuted:** used hits go out less often than chance would lose them.
- **The lists get longer.** critical-thinking-ai's go from about 4 hits to 8. Most of what comes in is a record the task cites by its
  code and the search could not reach.
- Whether a session uses what comes in cannot be replayed. That is the number to watch.

**The first run found a fault, now fixed.** icsp_notebook lost 8 of its own hits, some from lists with room left. Its commit
subjects name other repositories' tasks (`MODEL-001`); once those codes were known, each counted as one more task that changed the
file, and the file passed `max_tasks_per_file`. File history now reads the codes it read before.

## 3. All twelve instead of three

| Project | In | of these from the other nine | Out, own (three) | Out, own (twelve) | Used, lost (three / twelve) |
|---|---|---|---|---|---|
| icsp_notebook | 37 | 5 | 1 | 3 | 1 / 1 |
| squiddy | 83 | 25 | 30 | 45 | 0 / 1 |
| critical-thinking-ai | 109 | 4 | 23 | 26 | 1 / 1 |

The other nine add little and push out more of a project's own. So the list is three.

## 4. Seconds

One cold search (`seconds.py`), on a machine at load 48 to 88. CPU is the one to compare.

| Project | Repositories read, before / after | CPU s, before / after | Wall s, before / after |
|---|---|---|---|
| icsp_notebook | 1 / 4 | 2.6 / 18.9 | 2.6 / 29.3 |
| squiddy | 3 / 4 | 18.8 / 20.8 | 28.1 / 37.2 |
| critical-thinking-ai | 1 / 4 | 3.3 / 20.3 | 4.6 / 48.3 |
| factory | 1 / 3 | 7.6 / 21.1 | 25.1 / 69.2 |
| seldon | 3 / 4 | 19.5 / 22.2 | 59.9 / 61.8 |
| health-sync | 1 / 4 | 2.3 / 19.5 | 2.8 / 36.5 |
| hazbrief-mcp | 3 / 4 | 22.9 / 24.8 | 55.6 / 42.0 |

What a repository costs to read, alone, CPU seconds before the ranking (`measure.json`): squiddy 8.1, seldon 5.9, hazbrief-mcp 4.0,
factory 3.2, arnold 2.3, ai-readiness-kg 0.6, critical-thinking-ai 0.4, and under 0.3 for each other. squiddy and seldon cost most
because their registers are 1,349 and 729 YAML files.

## 5. What each search read before (step 1)

seldon: squiddy, arnold. squiddy: seldon, arnold. arnold and hazbrief-mcp: seldon, squiddy. Every other project: itself alone,
**factory too**. The task says factory reads twelve; those eleven are in its `portfolio.repositories`, which the search does not
read. slosh-pipe has no `recall:` block, so it gets no search.

## 6. Task by task

**u**: a dropped hit the task used.

### icsp_notebook

| Task | Before | After | In | Out |
|---|---|---|---|---|
| ICSP-059 | 4 | 8 | factory:F-076, squiddy:R-319, squiddy:R-375, squiddy:R-440 | - |
| ICSP-058 | 5 | 8 | squiddy:R-377, squiddy:R-438, squiddy:R-494 | - |
| ICSP-057 | 8 | 8 | - | - |
| ICSP-056 | 5 | 7 | factory:F-030, factory:F-069 | - |
| ICSP-055 | 5 | 6 | squiddy:R-431 | - |
| ICSP-054 | 6 | 6 | - | - |
| ICSP-053 | 8 | 8 | - | - |
| ICSP-052 | 7 | 8 | factory:F-044 | - |
| ICSP-051 | 4 | 7 | squiddy:R-440, squiddy:R-484, squiddy:R-399 | - |
| ICSP-050 | 6 | 6 | - | - |
| ICSP-049 | 7 | 7 | - | - |
| ICSP-048 | 6 | 8 | squiddy:R-440, squiddy:R-484 | - |
| ICSP-047 | 6 | 8 | factory:F-046, factory:F-049 | - |
| ICSP-046 | 3 | 8 | seldon:AD-034-R29, seldon:SEL-293, seldon:SEL-043, factory:FAC-09, factory:FAC-13, seldon:SEL-044 | icsp_notebook:ICSP-019R **u** |
| ICSP-045 | 5 | 8 | squiddy:R-440, factory:F-080, squiddy:R-484 | - |
| ICSP-019R | 6 | 8 | factory:F-024, factory:F-027 | - |
| ICSP-044 | 5 | 8 | factory:F-044, factory:FAC-540, factory:FAC-547 | - |
| ICSP-043 | 6 | 6 | - | - |
| ICSP-042 | 6 | 8 | factory:F-072, factory:F-073 | - |
| ICSP-040 | 5 | 6 | seldon:AD-030-R9 | - |

### squiddy

| Task | Before | After | In | Out |
|---|---|---|---|---|
| REVIEW-027-F2 | 8 | 8 | factory:FAC-89, factory:FAC-81 | seldon:AD-032-FC-10, squiddy:REVIEW-025 |
| REVIEW-027-F1 | 8 | 8 | factory:FAC-761, factory:FAC-684, factory:FAC-212, factory:FAC-604 | squiddy:R-352, squiddy:SQ-177, seldon:SEL-134, squiddy:REVIEW-023-F1 |
| REVIEW-027 | 8 | 8 | factory:F-048, factory:FAC-63, factory:F-045, factory:FAC-30, factory:FAC-44 | seldon:REVIEW-022, seldon:REVIEW-006, seldon:REVIEW-023, seldon:REVIEW-001, seldon:SEL-067 |
| SQ-323 | 8 | 8 | factory:FAC-730, factory:FAC-719, factory:OODA-337, factory:OODA-664, factory:FAC-754, factory:OODA-644, factory:FAC-198 | squiddy:R-218, squiddy:SQ-147, squiddy:SQ-036, squiddy:REVIEW-023, seldon:SEL-230, seldon:SEL-164, squiddy:R-275 |
| SQ-322 | 8 | 8 | seldon:AD-036-R21 | seldon:issue-45fa4a11 |
| REVIEW-026-F2 | 8 | 8 | squiddy:issue-c0d3c839, factory:OODA-042 | squiddy:issue-2852f991, squiddy:SQ-298 |
| REVIEW-026-F1 | 8 | 8 | factory:FAC-32, factory:FAC-394 | seldon:AD-038-R56, seldon:SEL-294 |
| SQ-321 | 8 | 8 | factory:FAC-49 | seldon:AD-033-R8 |
| SQ-318R | 8 | 8 | factory:OODA-276, factory:OODA-037, factory:OODA-027, factory:OODA-171, factory:OODA-126, factory:FAC-207 | seldon:SEL-142, squiddy:SQ-273, seldon:SEL-122, squiddy:REVIEW-006-F1R2, seldon:AD-034-R70, squiddy:REVIEW-015-F2 |
| REVIEW-026 | 8 | 8 | factory:F-048, factory:FAC-63, factory:F-045, factory:FAC-30, factory:FAC-44, factory:FAC-39 | seldon:REVIEW-022, seldon:REVIEW-006, seldon:REVIEW-023, seldon:REVIEW-001, seldon:SEL-067, squiddy:REVIEW-020 |
| SQ-320 | 8 | 8 | factory:OODA-642, factory:OODA-616 | squiddy:SQ-298, squiddy:SQ-270 |
| SQ-319 | 8 | 8 | factory:OODA-640 | squiddy:cfbd81e4 |
| REVIEW-025-F2 | 8 | 8 | factory:FAC-741, factory:FAC-162, factory:F-076, factory:FAC-290 | seldon:SEL-309, squiddy:SQ-306, arnold:2026-12-21_apple-health-clinical-medicat, seldon:SEL-098 |
| REVIEW-025-F1 | 8 | 8 | factory:FAC-610, factory:REVIEW-021, factory:FAC-376, squiddy:SQ-230, factory:FAC-609, factory:FAC-224 | seldon:REVIEW-027, seldon:SEL-355, squiddy:R-517, squiddy:REVIEW-015, squiddy:SQ-308, seldon:SEL-276 |
| SQ-318 | 8 | 8 | factory:OODA-649 | arnold:2026-12-02_three_factory_filings_are_ans |
| REVIEW-025 | 8 | 8 | factory:F-048, factory:FAC-63, factory:F-045, factory:FAC-30, factory:FAC-44, factory:FAC-39 | seldon:REVIEW-006, seldon:REVIEW-023, seldon:REVIEW-001, seldon:SEL-067, squiddy:REVIEW-019, squiddy:REVIEW-020 |
| SQ-317 | 8 | 8 | squiddy:SQ-283 | seldon:SEL-288 |
| SQ-316 | 8 | 8 | factory:FAC-455, factory:FAC-96, squiddy:SQ-160 | squiddy:SQ-228, seldon:SEL-328, squiddy:issue-9219bc51 |
| REVIEW-024-F1 | 8 | 8 | factory:FAC-424, factory:OODA-131, factory:OODA-178 | squiddy:issue-d2288f59, seldon:AD-038-R14, squiddy:REVIEW-015 |
| REVIEW-024-F2 | 8 | 8 | factory:FAC-659, factory:OODA-135 | squiddy:R-369, squiddy:R-508 |

### critical-thinking-ai

| Task | Before | After | In | Out |
|---|---|---|---|---|
| REVIEW-023 | 4 | 8 | factory:FAC-63, factory:F-048, factory:F-010, factory:FAC-30, factory:F-045, factory:FAC-527, factory:FAC-131 | critical-thinking-ai:CTAI-029, critical-thinking-ai:CTAI-179-OPT-IN, critical-thinking-ai:DN-001-R4 |
| CTAI-218 | 3 | 8 | squiddy:SQ-313, seldon:AD-036-R16, seldon:SEL-225, factory:F-031, factory:F-069 | - |
| CTAI-217 | 1 | 8 | squiddy:SQ-311, squiddy:R-517, squiddy:R-289, squiddy:R-368, squiddy:R-369, squiddy:R-398, squiddy:R-493 | - |
| CTAI-216 | 1 | 8 | squiddy:SQ-310, seldon:AD-036-R16, seldon:SEL-225, squiddy:SQ-309, seldon:AD-034-R26, seldon:SEL-284, squiddy:DI-177 | - |
| CTAI-215 | 2 | 8 | squiddy:SQ-309, seldon:AD-036-R16, seldon:SEL-225, seldon:AD-034-R26, seldon:SEL-284, squiddy:R-514 | - |
| CTAI-214 | 2 | 8 | squiddy:SQ-308, seldon:AD-036-R16, seldon:SEL-225, squiddy:R-510, factory:F-083, factory:F-046, factory:F-072 | critical-thinking-ai:DN-001-R6 |
| CTAI-213 | 5 | 8 | factory:F-044, squiddy:SQ-300, squiddy:R-508 | - |
| REVIEW-022-F1 | 2 | 8 | factory:REVIEW-022, factory:F-078, squiddy:DI-170, factory:F-053, factory:F-073, factory:F-075 | - |
| REVIEW-022 | 4 | 8 | factory:FAC-63, factory:F-048, factory:F-010, factory:FAC-30, factory:F-045, factory:FAC-527, factory:FAC-131 | critical-thinking-ai:CTAI-029, critical-thinking-ai:CTAI-179-OPT-IN, critical-thinking-ai:DN-001-R4 |
| CTAI-212 | 2 | 7 | seldon:SEL-347, seldon:AD-036-R16, seldon:SEL-225, seldon:AD-034-R26, seldon:SEL-284 | - |
| CTAI-211 | 8 | 8 | factory:F-044, squiddy:SQ-291, squiddy:SQ-292, squiddy:SQ-293, squiddy:R-491, squiddy:R-492, squiddy:R-493 | critical-thinking-ai:CTAI-036 **u**, critical-thinking-ai:CTAI-060, critical-thinking-ai:CTAI-091, critical-thinking-ai:CTAI-095, critical-thinking-ai:CTAI-102, critical-thinking-ai:CTAI-118, critical-thinking-ai:CTAI-146 |
| CTAI-210 | 3 | 8 | squiddy:SQ-296, seldon:AD-036-R16, squiddy:R-497, squiddy:R-216, seldon:AD-034-R26, seldon:SEL-284, squiddy:R-498 | critical-thinking-ai:DN-001-R5, critical-thinking-ai:DN-001-R6 |
| CTAI-209 | 4 | 8 | squiddy:SQ-294, seldon:AD-036-R16, seldon:SEL-225, seldon:AD-034-R26, seldon:SEL-284 | critical-thinking-ai:DN-001-R6 |
| CTAI-208 | 3 | 8 | squiddy:SQ-291, seldon:AD-036-R16, seldon:SEL-225, squiddy:R-456, squiddy:R-377 | - |
| CTAI-207 | 5 | 8 | seldon:SEL-337, seldon:AD-036-R16, seldon:SEL-225 | - |
| REVIEW-021-F1 | 5 | 8 | factory:REVIEW-021, factory:F-081, factory:F-048, factory:F-080 | critical-thinking-ai:DN-001-R6 |
| REVIEW-021 | 4 | 8 | factory:FAC-63, factory:F-048, factory:F-010, factory:FAC-30, factory:F-045, factory:FAC-527, factory:FAC-131 | critical-thinking-ai:CTAI-029, critical-thinking-ai:CTAI-179-OPT-IN, critical-thinking-ai:DN-001-R4 |
| CTAI-206 | 8 | 8 | factory:F-044 | critical-thinking-ai:CTAI-102 |
| CTAI-205 | 2 | 8 | squiddy:SQ-282, seldon:AD-036-R16, seldon:SEL-225, squiddy:SQ-272, factory:F-029, factory:F-068 | - |
| CTAI-204 | 8 | 8 | factory:F-044 | critical-thinking-ai:CTAI-081 |

### factory

| Task | Before | After | In | Out |
|---|---|---|---|---|
| FAC-772 | 8 | 8 | - | - |
| OODA-672 | 8 | 8 | seldon:SEL-368, seldon:SEL-163 | factory:FAC-381, factory:DIAG-008 |
| FAC-771 | 8 | 8 | - | - |
| FAC-770 | 8 | 8 | - | - |
| OODA-671 | 8 | 8 | squiddy:SQ-314, squiddy:SQ-323, seldon:SEL-163 | factory:FAC-381, factory:DIAG-008, factory:OODA-210 |
| REVIEW-031 | 8 | 8 | - | - |
| FAC-769 | 5 | 8 | squiddy:SQ-314, seldon:AD-036-R16, seldon:SEL-225, seldon:AD-038-R16, squiddy:R-274, squiddy:R-294 | factory:F-065, factory:F-080, factory:F-083 |
| OODA-670 | 8 | 8 | squiddy:SQ-313, seldon:SEL-114 | factory:FAC-189, factory:FAC-183 |
| FAC-768 | 2 | 8 | seldon:SEL-367, seldon:AD-036-R16, seldon:SEL-225, seldon:AD-034-R26, seldon:SEL-284, seldon:AD-034-R82 | - |
| FAC-767 | 7 | 8 | squiddy:SQ-205, squiddy:R-502, squiddy:R-503, seldon:AD-036-R68 | factory:F-004, factory:F-050, factory:F-081 |
| OODA-669 | 8 | 8 | seldon:SEL-163, seldon:AD-034-R42 | factory:FAC-381, factory:DIAG-008 |
| OODA-668 | 8 | 8 | squiddy:SQ-318R, seldon:SEL-163, seldon:AD-034-R42 | factory:DIAG-008, factory:OODA-210, factory:FAC-236 |
| FAC-766 | 8 | 8 | squiddy:SQ-312, seldon:AD-036-R16, seldon:SEL-225, seldon:AD-034-R26, seldon:SEL-284 | factory:F-080, factory:F-047, factory:F-052, factory:F-063, factory:F-070 |
| FAC-765 | 2 | 8 | seldon:SEL-365, seldon:AD-036-R16, seldon:SEL-225, seldon:AD-034-R26, seldon:SEL-284, seldon:AD-035-R16 | - |
| OODA-667 | 8 | 8 | seldon:SEL-163, seldon:AD-034-R42 | factory:DIAG-008, factory:OODA-210 |
| FAC-764 | 8 | 8 | - | - |
| OODA-666 | 8 | 8 | seldon:SEL-163, seldon:AD-034-R42 | factory:DIAG-008, factory:OODA-210 |
| FAC-763 | 8 | 8 | seldon:AD-038-R19 | factory:FAC-725 |
| OODA-665 | 8 | 8 | seldon:SEL-074, seldon:SEL-076 | factory:OODA-030, factory:FAC-87R |
| OODA-664 | 8 | 8 | seldon:SEL-074 | factory:FAC-339 |

### seldon

| Task | Before | After | In | Out |
|---|---|---|---|---|
| SEL-379 | 8 | 8 | factory:REVIEW-030, factory:F-075 | seldon:AD-034-R67, seldon:AD-038-R54 |
| REVIEW-030 | 8 | 8 | factory:FAC-63, factory:F-048, factory:F-010, factory:FAC-30, factory:F-045, factory:FAC-527, factory:FAC-131 | seldon:DIAG-007, seldon:SEL-065, squiddy:R-471, seldon:SEL-162, arnold:ADR-005, seldon:AD-034-R5, seldon:AD-037-R3 |
| SEL-378 | 8 | 8 | factory:F-053, factory:F-078 | squiddy:R-503, squiddy:R-349 |
| SEL-377 | 8 | 8 | factory:REVIEW-029, factory:F-045 | seldon:AD-034-R59, seldon:AD-034-R9 |
| SEL-376 | 8 | 8 | factory:F-027, factory:F-070, factory:F-077 | seldon:AD-034-R26, seldon:AD-037-R27, seldon:AD-038-R16 |
| SEL-375 | 8 | 8 | factory:F-044 | seldon:SEL-218 |
| REVIEW-029 | 8 | 8 | factory:FAC-63, factory:F-048, factory:F-010, factory:FAC-30, factory:F-045, factory:FAC-527, factory:FAC-131 | seldon:DIAG-007, seldon:SEL-065, squiddy:R-471, seldon:SEL-162, arnold:ADR-005, seldon:AD-034-R5, seldon:AD-037-R3 |
| SEL-374 | 8 | 8 | factory:REVIEW-028, factory:F-074 | squiddy:R-252, squiddy:R-484 |
| SEL-373 | 8 | 8 | factory:REVIEW-028 | squiddy:R-428 |
| SEL-371 | 8 | 8 | factory:F-044 | seldon:SEL-283 |
| REVIEW-028 | 8 | 8 | factory:FAC-63, factory:F-048, factory:F-010, factory:FAC-30, factory:F-045, factory:FAC-527 | seldon:DIAG-007, seldon:SEL-065, squiddy:R-471, seldon:SEL-162, arnold:ADR-005, seldon:AD-034-R5 |
| SEL-370 | 8 | 8 | factory:F-044, factory:FAC-735, factory:F-047, factory:FAC-61 | squiddy:R-486, seldon:AD-021, squiddy:R-238, squiddy:R-400 |
| SEL-369 | 8 | 8 | factory:F-044, factory:F-084 | squiddy:R-366, squiddy:R-399 |
| SEL-368 | 8 | 8 | factory:REVIEW-027, factory:F-079 | seldon:AD-020, seldon:AD-034-R18 |
| REVIEW-027 | 8 | 8 | factory:FAC-63, factory:F-048, factory:F-010, factory:FAC-30, factory:F-045 | seldon:DIAG-007, seldon:SEL-065, squiddy:R-471, seldon:SEL-162, arnold:ADR-005 |
| SEL-367 | 8 | 8 | factory:F-044, factory:F-046 | seldon:AD-031-R7, seldon:AD-034-R38 |
| SEL-366 | 8 | 8 | factory:F-044, factory:F-078, factory:F-080 | seldon:AD-029-A, seldon:AD-028, seldon:AD-036-R26 |
| SEL-365 | 8 | 8 | factory:F-044, factory:F-061 | seldon:AD-035-R13, squiddy:R-218 |
| SEL-364 | 8 | 8 | factory:OODA-381, factory:OODA-568, factory:FAC-589 | squiddy:SQ-245R, seldon:SEL-004, squiddy:R-375 |
| SEL-363 | 8 | 8 | factory:FAC-60, factory:FAC-611 | seldon:SEL-166, seldon:SEL-283 |
