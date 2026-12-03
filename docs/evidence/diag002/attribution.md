# DIAG-002: the count's queue_not_moving episodes, attributed (--now 2026-12-03T04:22:00Z, 14 days)

Made by `docs/evidence/diag002/attribute.py`; one row per episode in `episodes_attributed.csv`. 988 episodes; the point to look used for 'long' is 0.633 h.


## 1. Episodes the count says a person or a Desktop thread ended: what that first write was

| | n | hours |
|---|---|---|
| artifact_created | 54 | 279.5 |
| link_created | 21 | 17.2 |
| artifact_updated | 12 | 10.4 |
| artifact_state_changed -> accepted | 1 | 3.4 |
| all | 88 | 310.5 |

## 2. The same episodes: how the episode ended, and whether the build that launched was the task written about

| | n | hours |
|---|---|---|
| every slot ran a build / launched task is the one written about: yes | 31 | 173.8 |
| a build finished / launched task is the one written about: no_build_launched | 31 | 44.9 |
| every slot ran a build / launched task is the one written about: no | 8 | 2.3 |
| a build launched / launched task is the one written about: yes | 5 | 9.1 |
| the waiting work left the queue / launched task is the one written about: yes | 4 | 2.8 |
| a build launched / launched task is the one written about: no | 4 | 5.0 |
| the waiting work left the queue / launched task is the one written about: no_build_launched | 3 | 3.2 |
| the waiting work left the queue / launched task is the one written about: no | 2 | 69.3 |
| all | 88 | 310.5 |

## 3. The same episodes: first write, by whether the episode was already past the point to look when it came

| | n | hours |
|---|---|---|
| artifact_created / before the point to look | 34 | 18.8 |
| artifact_created / after the point to look | 20 | 260.7 |
| link_created / before the point to look | 19 | 12.6 |
| artifact_updated / before the point to look | 10 | 5.1 |
| artifact_updated / after the point to look | 2 | 5.3 |
| link_created / after the point to look | 2 | 4.6 |
| artifact_state_changed -> accepted / after the point to look | 1 | 3.4 |
| all | 88 | 310.5 |

## 4. Closed episodes longer than the point to look (227): seconds by what the passes read

| reading of the pass in force | hours | share |
|---|---|---|
| nothing_eligible:filing+no_source_file | 195.5 | 22% |
| no_pass_started:machine_awake | 193.8 | 22% |
| nothing_eligible:filing+no_header+no_source_file | 144.1 | 16% |
| no_pass_started:no_power_record | 101.3 | 11% |
| nothing_eligible:filing | 68.9 | 8% |
| launched_build | 47.6 | 5% |
| stopped | 24.6 | 3% |
| nothing_eligible:filing+no_source_file+premise_false | 21.3 | 2% |
| no_pass_started:machine_asleep | 20.1 | 2% |
| refused:environment_in_flight | 13.4 | 2% |
| nothing_eligible:filing+no_header+no_source_file+waits_on_unsatisfied | 10.9 | 1% |
| nothing_eligible:unnamed | 8.6 | 1% |
| nothing_eligible:dirty_tree | 5.0 | 1% |
| nothing_eligible:filing+governing_unverified+no_source_file | 4.8 | 1% |
| launched_check_in_only | 4.3 | 0% |
| nothing_eligible:no_source_file | 3.9 | 0% |
| nothing_launched:slot_free:exclusive+exclusive_waits+overlap | 3.9 | 0% |
| premise_waiting | 3.3 | 0% |
| nothing_eligible:above_band+filing | 3.2 | 0% |
| nothing_eligible:governing_unverified+no_source_file | 1.4 | 0% |
| nothing_launched:every_slot_running:exclusive+exclusive_waits | 1.3 | 0% |
| nothing_launched:slot_free:exclusive+exclusive_waits | 1.2 | 0% |
| nothing_launched:every_slot_running:exclusive+exclusive_waits+overlap | 1.2 | 0% |
| refused:parallel_not_opted_in | 0.7 | 0% |
| nothing_launched:every_slot_running:exclusive_waits+max_parallel+overlap | 0.5 | 0% |
| nothing_launched:slot_free:no_wait_line | 0.2 | 0% |
| lease_held | 0.2 | 0% |
| nothing_launched:every_slot_running:exclusive_waits+overlap | 0.1 | 0% |
| nothing_launched:every_slot_running:exclusive+exclusive_waits+max_parallel+overlap | 0.1 | 0% |
| nothing_launched:slot_free:overlap | 0.1 | 0% |
| nothing_eligible:dirty_tree+filing+no_header+no_source_file | 0.1 | 0% |
| nothing_eligible:dirty_tree+filing+no_source_file | 0.1 | 0% |
| pass_not_finished | 0.0 | 0% |
| all | 885.7 | |

### by repository (hours; readings over 1 h)

- ai-readiness-kg: stopped 24.6, no_pass_started:machine_asleep 1.9
- critical-thinking-ai: no_pass_started:machine_awake 42.0, launched_build 9.5, no_pass_started:no_power_record 4.2, no_pass_started:machine_asleep 3.5, nothing_eligible:above_band+filing 3.2
- factory: nothing_eligible:filing 68.9, no_pass_started:machine_awake 21.2, no_pass_started:no_power_record 9.0, nothing_eligible:unnamed 8.6, launched_build 7.8, refused:environment_in_flight 7.2, no_pass_started:machine_asleep 4.7, launched_check_in_only 4.3, nothing_launched:slot_free:exclusive+exclusive_waits+overlap 3.9, premise_waiting 3.1, nothing_eligible:dirty_tree 2.8, nothing_launched:every_slot_running:exclusive+exclusive_waits 1.3, nothing_launched:slot_free:exclusive+exclusive_waits 1.2, nothing_launched:every_slot_running:exclusive+exclusive_waits+overlap 1.2
- hazbrief-mcp: no_pass_started:machine_awake 21.7, no_pass_started:no_power_record 10.1, refused:environment_in_flight 4.6, launched_build 4.3, nothing_eligible:no_source_file 3.2, nothing_eligible:dirty_tree 2.2, nothing_eligible:filing+no_source_file 1.5, nothing_eligible:governing_unverified+no_source_file 1.4
- seldon: nothing_eligible:filing+no_header+no_source_file 144.1, no_pass_started:machine_awake 46.9, no_pass_started:no_power_record 41.0, nothing_eligible:filing+no_source_file+premise_false 21.3, launched_build 14.0, nothing_eligible:filing+no_header+no_source_file+waits_on_unsatisfied 10.9, no_pass_started:machine_asleep 4.0, refused:environment_in_flight 1.0
- squiddy: nothing_eligible:filing+no_source_file 193.2, no_pass_started:machine_awake 61.9, no_pass_started:no_power_record 37.0, launched_build 12.0, no_pass_started:machine_asleep 5.5, nothing_eligible:filing+governing_unverified+no_source_file 4.8

## 5. Closed episodes longer than the point to look, by the reading that held most of each

| | n | hours |
|---|---|---|
| no_pass_started:machine_awake | 123 | 228.3 |
| no_pass_started:no_power_record | 46 | 100.7 |
| nothing_eligible:filing+no_header+no_source_file | 8 | 160.2 |
| no_pass_started:machine_asleep | 7 | 14.2 |
| refused:environment_in_flight | 7 | 13.7 |
| nothing_eligible:filing+no_source_file | 7 | 203.7 |
| nothing_launched:slot_free:exclusive+exclusive_waits+overlap | 5 | 4.5 |
| nothing_eligible:unnamed | 4 | 12.8 |
| stopped | 2 | 26.7 |
| nothing_eligible:filing | 2 | 70.4 |
| launched_check_in_only | 2 | 1.5 |
| nothing_launched:every_slot_running:exclusive+exclusive_waits+overlap | 2 | 2.2 |
| nothing_eligible:filing+no_source_file+premise_false | 2 | 22.4 |
| nothing_eligible:above_band+filing | 1 | 3.2 |
| refused:parallel_not_opted_in | 1 | 1.0 |
| nothing_launched:every_slot_running:exclusive+exclusive_waits | 1 | 1.0 |
| nothing_launched:slot_free:exclusive+exclusive_waits | 1 | 2.1 |
| nothing_launched:every_slot_running:exclusive_waits+max_parallel+overlap | 1 | 0.7 |
| premise_waiting | 1 | 4.7 |
| nothing_eligible:dirty_tree | 1 | 2.2 |
| nothing_eligible:governing_unverified+no_source_file | 1 | 1.5 |
| nothing_eligible:no_source_file | 1 | 3.0 |
| nothing_eligible:filing+governing_unverified+no_source_file | 1 | 5.0 |
| all | 227 | 885.7 |

## 6. Closed episodes longer than the point to look, by who the count says ended them

| | n | hours |
|---|---|---|
| no_person | 185 | 583.0 |
| person | 42 | 302.7 |
| all | 227 | 885.7 |

## 7. Closed episodes at or under the point to look, by the reading that held most of each

| | n | hours |
|---|---|---|
| launched_build | 556 | 74.6 |
| launched_check_in_only | 47 | 11.4 |
| no_pass_started:machine_awake | 29 | 16.5 |
| nothing_eligible:filing | 27 | 2.0 |
| nothing_eligible:no_source_file | 16 | 1.5 |
| nothing_launched:slot_free:exclusive+exclusive_waits+overlap | 11 | 2.4 |
| nothing_eligible:unnamed | 8 | 0.3 |
| nothing_launched:every_slot_running:overlap | 8 | 1.7 |
| nothing_eligible:filing+no_source_file | 8 | 0.5 |
| refused:environment_in_flight | 6 | 1.6 |
| lease_held | 6 | 0.7 |
| nothing_launched:every_slot_running:exclusive+exclusive_waits+overlap | 5 | 0.8 |
| nothing_eligible:filing+no_header+no_source_file | 5 | 2.0 |
| no_pass_started:no_power_record | 3 | 1.7 |
| nothing_launched:every_slot_running:no_wait_line | 2 | 0.2 |
| nothing_launched:slot_free:exclusive+exclusive_waits | 2 | 0.3 |
| nothing_launched:every_slot_running:exclusive+exclusive_waits | 2 | 0.2 |
| nothing_launched:slot_free:exclusive_waits+overlap | 2 | 0.6 |
| nothing_launched:slot_free:no_wait_line | 2 | 0.0 |
| nothing_launched:every_slot_running:max_parallel+overlap | 2 | 0.2 |
| nothing_eligible:filing+waits_on_unsatisfied | 1 | 0.1 |
| nothing_eligible:above_band+filing | 1 | 0.0 |
| nothing_eligible:filing+governing_unverified | 1 | 0.1 |
| nothing_eligible:filing+source_file_missing | 1 | 0.1 |
| nothing_eligible:governing_unverified | 1 | 0.5 |
| nothing_launched:every_slot_running:exclusive_waits+max_parallel | 1 | 0.4 |
| nothing_launched:slot_free:overlap | 1 | 0.5 |
| nothing_launched:every_slot_running:exclusive+exclusive_waits+max_parallel+overlap | 1 | 0.1 |
| nothing_eligible:dirty_tree+no_source_file | 1 | 0.1 |
| nothing_eligible:above_band+no_source_file | 1 | 0.2 |
| premise_waiting | 1 | 0.6 |
| pass_not_finished | 1 | 0.0 |
| all | 759 | 121.8 |

## 8. factory episodes from its one-slot days read as `1 of 2 slot(s) running`

| | n | hours |
|---|---|---|
| no_person | 127 | 40.4 |
| person | 9 | 14.0 |
| all | 136 | 54.4 |

Of these, longer than the point to look: 12.

## 9. Every closed episode by slots as read

| | n | hours |
|---|---|---|
| factory: 1 of 2 | 214 | 75.1 |
| factory: 0 of 2 | 202 | 143.8 |
| critical-thinking-ai: 0 of 1 | 195 | 82.8 |
| seldon: 0 of 1 | 174 | 302.4 |
| squiddy: 0 of 1 | 101 | 320.2 |
| hazbrief-mcp: 0 of 1 | 88 | 55.9 |
| aacps-ai-policy: 0 of 1 | 10 | 0.5 |
| ai-readiness-kg: 0 of 1 | 2 | 26.7 |
| all | 986 | 1007.5 |

## 11. Every closed episode by what it was

| | n | hours |
|---|---|---|
| B. the hand-off between two passes (a pass had just launched or landed work) | 475 | 57.0 |
| A. every slot ran a build for most of it (no wait: the replay dated it back to the last build move) | 338 | 386.2 |
| C. the dispatcher read no candidate (the count's waiting task was not one then) | 99 | 491.9 |
| H. candidates deferred (exclusive+exclusive_waits+overlap) | 22 | 8.8 |
| F. whole pass refused (environment_in_flight) | 12 | 15.1 |
| E. no pass started for over 3 polls, machine awake or no power record (a long pass, or no dispatcher) | 9 | 7.1 |
| J. other (lease_held) | 6 | 0.7 |
| H. candidates deferred (exclusive+exclusive_waits) | 5 | 2.5 |
| H. candidates deferred (overlap) | 5 | 0.9 |
| H. candidates deferred (no_wait_line) | 3 | 0.1 |
| G. dispatch stopped by its owner | 2 | 26.7 |
| D. no pass started: the machine slept | 2 | 3.5 |
| H. candidates deferred (exclusive_waits+overlap) | 2 | 0.6 |
| I. every chosen task's premise false | 2 | 5.3 |
| F. whole pass refused (parallel_not_opted_in) | 1 | 1.0 |
| H. candidates deferred (exclusive+exclusive_waits+max_parallel+overlap) | 1 | 0.1 |
| H. candidates deferred (max_parallel+overlap) | 1 | 0.0 |
| J. other (pass_not_finished) | 1 | 0.0 |
| all | 986 | 1007.5 |

## 12. Closed episodes longer than the point to look by what it was

| | n | hours |
|---|---|---|
| A. every slot ran a build for most of it (no wait: the replay dated it back to the last build move) | 175 | 339.2 |
| C. the dispatcher read no candidate (the count's waiting task was not one then) | 28 | 484.4 |
| F. whole pass refused (environment_in_flight) | 7 | 13.7 |
| H. candidates deferred (exclusive+exclusive_waits+overlap) | 6 | 5.7 |
| G. dispatch stopped by its owner | 2 | 26.7 |
| D. no pass started: the machine slept | 2 | 3.5 |
| B. the hand-off between two passes (a pass had just launched or landed work) | 2 | 1.5 |
| E. no pass started for over 3 polls, machine awake or no power record (a long pass, or no dispatcher) | 2 | 3.2 |
| F. whole pass refused (parallel_not_opted_in) | 1 | 1.0 |
| H. candidates deferred (exclusive+exclusive_waits) | 1 | 2.1 |
| I. every chosen task's premise false | 1 | 4.7 |
| all | 227 | 885.7 |

## 13. Episodes the count says a person or a Desktop thread ended, by what it was

| | n | hours |
|---|---|---|
| C. the dispatcher read no candidate (the count's waiting task was not one then) | 36 | 254.3 |
| A. every slot ran a build for most of it (no wait: the replay dated it back to the last build move) | 28 | 40.3 |
| B. the hand-off between two passes (a pass had just launched or landed work) | 15 | 1.6 |
| F. whole pass refused (environment_in_flight) | 3 | 7.8 |
| H. candidates deferred (exclusive+exclusive_waits+overlap) | 3 | 2.3 |
| J. other (lease_held) | 1 | 0.1 |
| D. no pass started: the machine slept | 1 | 2.3 |
| E. no pass started for over 3 polls, machine awake or no power record (a long pass, or no dispatcher) | 1 | 1.7 |
| all | 88 | 310.5 |

## 14. The same, longer than the point to look

| | n | hours |
|---|---|---|
| A. every slot ran a build for most of it (no wait: the replay dated it back to the last build move) | 19 | 38.4 |
| C. the dispatcher read no candidate (the count's waiting task was not one then) | 16 | 250.5 |
| F. whole pass refused (environment_in_flight) | 3 | 7.8 |
| H. candidates deferred (exclusive+exclusive_waits+overlap) | 2 | 2.0 |
| D. no pass started: the machine slept | 1 | 2.3 |
| E. no pass started for over 3 polls, machine awake or no power record (a long pass, or no dispatcher) | 1 | 1.7 |
| all | 42 | 302.7 |

## 15. Closed episodes by how the count says each ended and whether a slot was free

| | n | hours |
|---|---|---|
| every slot ran a build / slot free | 356 | 451.0 |
| a build finished / slot free under half the time | 334 | 385.7 |
| a build launched / slot free | 157 | 48.3 |
| a build finished / slot free | 90 | 20.2 |
| the waiting work left the queue / slot free | 45 | 101.8 |
| every slot ran a build / slot free under half the time | 3 | 0.5 |
| the waiting work left the queue / slot free under half the time | 1 | 0.0 |
| all | 986 | 1007.5 |

## 16. Closed episodes with every slot running a build for most of it (A), by repository

| | n | hours |
|---|---|---|
| factory | 143 | 69.3 |
| seldon | 69 | 106.2 |
| critical-thinking-ai | 63 | 67.3 |
| squiddy | 47 | 107.7 |
| hazbrief-mcp | 16 | 35.6 |
| all | 338 | 386.2 |

## 17. The point to look (80th percentile of episodes that ended with no person), recomputed

| sample | n | p50 | p80 |
|---|---|---|---|
| as the count has it | 898 | 0.117 | 0.703 |
| without A | 588 | 0.098 | 0.191 |
| without A and C | 525 | 0.099 | 0.189 |

## 10. Open episodes

- arnold: since 2026-11-19T04:22:00Z (336.0 h), waiting d029266e, 09b77e62, 388b4d4c, 519887a4, 232ae1e4, 2ee054b7, 7420c207; no_pass_log_for_this_time=1012565; stopped=187703; no_pass_started:machine_asleep=8793; no_pass_started:machine_awake=539
- factory: since 2026-12-03T04:18:31Z (0.058 h), waiting DIAG-005, DIAG-006, DIAG-007, FAC-199, FAC-200, FAC-201, FAC-202, FAC-203, FAC-204; nothing_launched:slot_free:overlap=160; launched_check_in_only=48
