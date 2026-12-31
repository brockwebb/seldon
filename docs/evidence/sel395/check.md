# SEL-395: arnold's answer, checked again on 2026-12-31 (arnold main at 19de75e1)

arnold's own `docs/evidence/arn047/replay.py`, run by seldon with its `recall:` block as it stood before (`6228cb86`), and
with seldon's reference alone (`touch`). In each output "old" is the block named and "new" is what arnold committed.

## Against the block arnold had before

    tasks with a `Recall used:` line that names something: 30; matched to a record: 29
    records named: 43; handed by the old settings: 35; by the new: 35
    hits handed in all: old 232, new 232
    new hits by repository: {'factory': 75, 'arnold': 142, 'seldon': 6, 'squiddy': 9}

## Against the reference alone (`touch`)

    tasks with a `Recall used:` line that names something: 30; matched to a record: 29
    records named: 43; handed by the old settings: 15; by the new: 35
    hits handed in all: old 177, new 232
    new hits by repository: {'factory': 75, 'arnold': 142, 'seldon': 6, 'squiddy': 9}
      old no   new yes  2026-12-21_coq10-order-url-from-the-web  used 2026-12-20_intake-tracker_RESULT
      old no   new yes  2026-12-21_coq10-order-url-from-the-web  used 2026-12-21_intake-page-ingest-from-downloads_RESULT
      old no   new yes  2026-12-21_intake-page-ingest-from-downloads  used 2026-12-20_intake-tracker_RESULT
      old no   new no   2026-12-21_nutrition-dashboard-page  used 2026-12-20_intake-tracker_RESULT
      old no   new yes  2026-12-21_nutrition-page-fiber-and-sugar-lin  used 2026-12-21_nutrition-dashboard-page_RESULT
      old yes  new yes  2026-12-24_ARN-002_eleven_scripts_and_one_tes  used 2026-12-23_ARN-001_filing_51bf0540_is_answered_the_neo4j_password_leaves_the_tracked_headl
      old no   new yes  2026-12-24_gaps-in-training-are-found-by-rule  used 2026-12-24_muscle-check-pass-1-the-rules-the-sources-and-the-audited-exercises_RESULT
      old no   new yes  2026-12-24_gaps-in-training-are-found-by-rule  used 2026-12-24_muscle-check-pass-2-the-rest-of-the-past-year-unconventional-lifts-first_RESULT
      old yes  new no   2026-12-25_ARN-013_claude_md_tells_a_session_  used 2026-12-25_ARN-011_a_merge_runs_the_tests_its_change_needs_not_every_suite_so_the_test_li_
      old yes  new no   2026-12-25_ARN-015_his_ideas_on_shared_settin  used 2026-12-23_ARN-001_filing_51bf0540_is_answered_the_neo4j_password_leaves_the_tracked_headl
      old no   new yes  2026-12-25_a-swarm-checks-the-exercises-he-co  used 2026-12-24_muscle-check-pass-3-everything-older-and-new-exercises-from-now-on_RESULT
      old no   new no   2026-12-25_a-swarm-checks-the-exercises-he-co  used 2026-12-25_every-exercise-he-uses-has-its-movement-pattern_RESULT
      old no   new yes  2026-12-25_a-swarm-checks-the-work-of-decembe  used 2026-12-25_a-swarm-checks-last-nights-work_RESULT
      old no   new no   2026-12-25_a-swarm-shows-which-muscles-and-te  used 2026-12-24_gaps-in-training-are-found-by-rule-and-come-with-exercises-to-fill-them_RESULT
      old yes  new yes  2026-12-25_a-workout-and-its-device-sessions-  used ADR-008
      old yes  new yes  2026-12-25_arnold-runs-two-jobs-at-once  used 2026-12-24_ARN-004_finished_work_in_arnold_can_merge_a_merge_gate_that_runs_in_a_worktree_
      old no   new yes  2026-12-25_every-exercise-he-uses-has-its-mov  used 2026-12-24_muscle-check-pass-1-the-rules-the-sources-and-the-audited-exercises_RESULT
      old no   new yes  2026-12-25_exercises-that-are-the-same-are-jo  used 2026-12-24_muscle-check-pass-2-the-rest-of-the-past-year-unconventional-lifts-first_RESULT
      old yes  new yes  2026-12-25_exercises-that-are-the-same-are-jo  used ADR-016
      old no   new no   2026-12-25_the-training-papers-are-acquired-a  used 2026-12-24_muscle-check-pass-1-the-rules-the-sources-and-the-audited-exercises_RESULT
      old no   new yes  2026-12-27_ARN-018_each_day_has_its_maintenan  used 2026-12-21_nutrition-page-fiber-and-sugar-lines_RESULT
      old no   new yes  2026-12-27_ARN-019_rolling_averages_a_steady_  used 2026-12-21_nutrition-page-fiber-and-sugar-lines_RESULT
      old no   new yes  2026-12-27_ARN-022_new_weigh_ins_come_from_th  used 2026-12-21_body-weight-in-arnold-with-time_RESULT
      old no   new yes  2026-12-27_ARN-022_new_weigh_ins_come_from_th  used 2026-12-25_an-apple-health-export-in-downloads-is-loaded-by-itself_RESULT
      old yes  new yes  2026-12-27_ARN-025_a_unit_that_is_wrong_stops  used 2026-12-27_ARN-022_new_weigh_ins_come_from_the_phone_without_a_full_health_export_RESULT
      old yes  new yes  2026-12-28_ARN-028_the_health_bridge_receiver  used 2026-12-27_ARN-022_new_weigh_ins_come_from_the_phone_without_a_full_health_export_RESULT
      old yes  new yes  2026-12-28_ARN-028_the_health_bridge_receiver  used 2026-12-27_ARN-024_the_macs_half_of_the_phones_weight_path_is_installed_and_running_RESULT
      old no   new yes  2026-12-28_ARN-030_every_food_has_its_vitamin  used 2026-12-21_nutrition-dashboard-page_RESULT
      old no   new yes  2026-12-28_ARN-030_every_food_has_its_vitamin  used 2026-12-21_nutrition-page-fiber-and-sugar-lines_RESULT
      old yes  new yes  2026-12-28_ARN-030_every_food_has_its_vitamin  used 2026-12-27_ARN-019_rolling_averages_a_steady_saturated_fat_amount_and_net_calories_beside_
      old no   new yes  2026-12-29_ARN-035_filing_2fbc0170_is_answere  used 2026-12-27_ARN-022_new_weigh_ins_come_from_the_phone_without_a_full_health_export_RESULT
      old no   new yes  2026-12-29_ARN-035_filing_2fbc0170_is_answere  used 2026-12-27_ARN-025_a_unit_that_is_wrong_stops_a_phone_series_before_it_replaces_a_day_RESU
      old yes  new yes  2026-12-29_ARN-035_filing_2fbc0170_is_answere  used 2026-12-28_ARN-028_the_health_bridge_receiver_and_everything_built_for_it_is_removed_RESUL
      old no   new yes  2026-12-29_ARN-037_added_sugar_has_a_daily_li  used 2026-12-21_nutrition-page-fiber-and-sugar-lines_RESULT
      old no   new no   2026-12-29_ARN-037_added_sugar_has_a_daily_li  used 2026-12-27_ARN-019_rolling_averages_a_steady_saturated_fat_amount_and_net_calories_beside_
      old yes  new yes  2026-12-29_ARN-038_correction_food_totals_are  used 2026-12-28_ARN-030_every_food_has_its_vitamins_and_minerals_beside_the_supplements_RESULT
      old no   new yes  2026-12-29_ARN-038_correction_food_totals_are  used 2026-12-28_ARN-031_the_vitamins_added_to_his_energy_drinks_are_counted_RESULT
      old yes  new no   2026-12-29_ARN-039_every_food_value_keeps_its  used 2026-12-28_ARN-030_every_food_has_its_vitamins_and_minerals_beside_the_supplements_RESULT
      old yes  new yes  2026-12-29_ARN-041_label_nutrients_nutritrace  used 2026-12-28_ARN-030_every_food_has_its_vitamins_and_minerals_beside_the_supplements_RESULT
      old yes  new yes  2026-12-29_ARN-041_label_nutrients_nutritrace  used 2026-12-28_ARN-031_the_vitamins_added_to_his_energy_drinks_are_counted_RESULT
      old no   new yes  2026-12-30_ARN-044_the_video_links_the_exerci  used 2026-12-25_every-exercise-he-uses-says-how-it-is-done-with-a-source_RESULT
      old no   new yes  2026-12-30_ARN-045_thirty_kettlebell_mace_and  used 2026-12-25_a-swarm-checks-the-exercises-he-could-do-with-what-he-owns-and-never-has_RESULT
      old no   new yes  2026-12-30_ARN-045_thirty_kettlebell_mace_and  used 2026-12-25_every-exercise-he-uses-has-its-movement-pattern_RESULT

arnold counted 77 factory hits, 139 of its own and 10 of squiddy's where this run counts 75, 142 and 9. The cause was not looked for.

## The ids: `python -B docs/evidence/governed_id_length/count.py <arnold>`

    governed files: 626
    ids over 208 bytes: 0
    ids that two files share: 0
    longest id: 202 bytes
    ids that differ from the whole slug: 0
    manifest entries: 644, longest id 202 bytes, id not what doc_id_for makes from source_url: 0
