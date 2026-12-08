"""SEL-189 Job 3: per-test classes for the costliest 10 files, with JUnit seconds; renders markdown tables."""
import xml.etree.ElementTree as ET, collections, json
J='/Users/brock/GitHub/critical-thinking-ai/logs/dispatch/2026-12-06_CTAI-089_the_merge_gate_runs_what_a_change_touched_by_declared_slices_as_factory_fac312_did_and_the_whole_suite_runs_on_main_on_a_schedule.gate.20261206T170302Z-83a5058b.p41332.junit.xml'
by=collections.defaultdict(list)
for tc in ET.parse(J).iter('testcase'):
    cn=tc.get('classname','')
    f='tests/'+cn.split('.')[-1]+'.py'
    by[f].append((tc.get('name'),float(tc.get('time',0))))

S='scripts/'
# (file, test base name, class, where the rule lives, note)
C = {
'tests/test_ctai014.py': [
 ('test_a_killed_judge_pass_resumes_to_the_same_result_with_no_unit_asked_twice','W','the pass: `links.py pilot` killed by SIGKILL and resumed in a child (tests/test_ctai014.py:66-98)','section 15.8 asks for a real kill; cost is the real-ledger replay in `_prepare` (:27, `common14.graph_state`) and in each of three child runs, plus 0.05 s mock sleeps'),
 ('test_kappa_is_cohens','R1','`scripts/ctai014/links.py:480-490 kappa`',''),
 ('test_the_pilot_sample_is_stratified_and_seeded','R1','`scripts/ctai014/links.py:157-186 pilot_sample`',''),
 ('test_the_rds_reader_decodes_a_frame','R1','`scripts/ctai014/rds.py:310-323 read_frame` (reads only the path it is given)',''),
],
'tests/test_ctai066.py': [
 ('test_the_rule_and_the_search_settings_are_ctai015s_unchanged','W-data','config equality in the test (:49-56)',''),
 ('test_points_reuse_by_reference_and_never_copy','W-data','`scripts/ctai066/run.py:73-99 check_reuse_rated` over the real records','asserts the book\'s point ids (:62)'),
 ('test_a_reuse_from_a_record_that_does_not_rate_it_is_refused','R2','`scripts/ctai066/run.py:73-99 check_reuse_rated` (reads the rated records through `rated_elsewhere` :68-72)','becomes `reuse_errors(pts, rated) -> list`'),
 ('test_every_cited_range_is_pinned_and_current','W-data','`scripts/ctai057/run.py:111-125 check_pins` over the real tree',''),
 ('test_every_candidate_has_exactly_one_verdict_with_a_reason','W-data','`scripts/ctai057/run.py:238-262 check_screen` over the real screen',''),
 ('test_an_unread_candidate_is_refused','R2','`scripts/ctai057/run.py:238-262 check_screen` (reads screen.yaml at :241)','becomes `screen_errors(screen, pts, cands)`'),
 ('test_the_screen_is_the_reading_records_projection','W-data','`scripts/ctai057/run.py:196-235 build_screen` output equals the committed file',''),
 ('test_reused_points_show_the_rating_their_record_gives','W-data','committed pages against the records (:101-109)',''),
 ('test_the_plan_carries_the_amendment_row_and_still_checks','W-data','plan text (:112-116)','residue: a one-time plan row'),
 ('test_earlier_records_and_pages_are_untouched','W','four generator `--check`/`check` children (:119-125)','re-runs CTAI-015 x2, CTAI-057 and CTAI-065 checks that their own files run; each replays the ledger'),
 ('test_every_generated_file_is_current_and_the_pages_load_nothing','W','`scripts/ctai066/run.py check` child (:128-133)','the FORBIDDEN-resource half is a string scan in the test'),
],
'tests/test_review010f1.py': [
 ('test_f01_the_w7_drivers_read_one_list_of_rated_records','W-data','configs (:51-58)',''),
 ('test_f01_the_live_promise_lists_every_point_a_serving_chapter_shows','W-data','`scripts/ctai065/run.py:190-210 check_promise` over the real records','point ids F01..F06, M01..M04 (:64-65)'),
 ('test_f01_a_record_serving_a_capability_makes_a_row_that_omits_its_points_refused','R2','`scripts/ctai065/run.py:190-210 check_promise` with `shown_by_serving_chapters` :149-168 (reads each record\'s files)',''),
 ('test_f01_a_serves_line_that_does_not_parse_is_refused','R1','`scripts/ctai065/run.py:136-148 serves_of`','reached through check_promise'),
 ('test_f01_the_chapter_1_page_shows_every_promised_rating_from_its_record','W-data','committed page against records',''),
 ('test_f02_an_export_lacking_the_extracted_work_fails_the_spot_check','R2','`scripts/ctai064/spot_check.py:21-29 main` delegating to `scripts/ctai006/spot_check.py:51-109 main` (CLI child)',''),
 ('test_f02_a_draw_shorter_than_n_fails_and_a_full_one_passes','R2','`scripts/ctai006/spot_check.py:51-109 main` (reads units, parse store, export)',''),
 ('test_f03_the_rule_sentence_is_built_from_the_rule_applied','R1','`scripts/ctai015/page.py:86-101 rule_sentence`',''),
 ('test_f03_every_chapter_page_names_every_status_not_counted','W-data','committed pages against `rule_sentence` (7 parametrized)',''),
 ('test_f03_the_three_drivers_and_ctai015s_page_share_one_rule_sentence','W-data','source text scan (:160-165)',''),
 ('test_every_regenerated_page_is_current','W','four generator check children (:168-173; 4 parametrized)','duplicates test_ctai015/057/065/066 currency checks'),
],
'tests/test_ctai065.py': [
 ('test_the_rule_and_the_search_settings_are_ctai015s_unchanged','W-data','config equality',''),
 ('test_points_reuse_by_reference_and_never_copy','W-data','points files',''),
 ('test_every_one_of_ctai015s_27_points_is_allocated_once_by_its_own_used_by','W-data','`check_allocation` over the real points',''),
 ('test_a_wrong_allocation_is_refused','R2','`scripts/ctai065/run.py:169-189 check_allocation` (reads CTAI-015\'s points through `points15` :101-104)',''),
 ('test_the_promise_lists_c1_to_c9_and_only_rated_points','R2','`scripts/ctai065/run.py:190-210 check_promise`','half W-data (real promise), half a mutated input'),
 ('test_every_cited_range_is_pinned_and_current','W-data','`check_pins` over the real tree',''),
 ('test_every_candidate_has_exactly_one_verdict_with_a_reason','W-data','`check_screen` over the real screen',''),
 ('test_an_unread_candidate_is_refused','R2','`scripts/ctai057/run.py:238-262 check_screen`',''),
 ('test_the_screen_is_the_reading_records_projection','W-data','`build_screen` equals committed file',''),
 ('test_a_relabel_that_misses_fails_loud','R1','`scripts/ctai065/run.py:62-71 retitle`',''),
 ('test_ctai015s_ratings_on_the_chapter_1_page_are_read_not_changed','W-data','committed page',''),
 ('test_chapter_1s_record_and_page_and_ctai057s_are_untouched','W','three generator check children (:118-123)','duplicates test_ctai015 and test_ctai057'),
 ('test_every_generated_file_is_current_and_the_pages_load_nothing','W','`scripts/ctai065/run.py check` child',''),
],
'tests/test_review009f1.py': [
 ('test_f01_a_row_keyed_with_the_old_rule_digest_is_read_under_its_identity','R2','`scripts/ctai007/fetch_free.py:501-517 rows` (reads the checkpoint); `identity` :321-326 is R1',''),
 ('test_f01_the_unit_key_does_not_change_with_the_network_rule_but_does_with_its_inputs','R1','`scripts/ctai050/fetch.py:74-78 unit_key`, `scripts/ctai007/fetch_free.py:310-320 unit_key`',''),
 ('test_f01_a_finished_row_survives_a_narrowed_rule','R1','`scripts/ctai007/fetch_free.py:327-341 finished`',''),
 ('test_f01_a_refusal_the_current_rule_lifts_runs_the_unit_again','R1','`fetch_free.finished` over `scripts/egress.py:180-185 lifted` (3 parametrized)',''),
 ('test_f01_a_redirect_down_from_https_is_still_refused_when_the_host_is_allowed','R1','`scripts/egress.py:180-185 lifted`, `:109-134 recorded_refusals`',''),
 ('test_f01_ctai052_routes_and_rows_rerun_a_lifted_refusal','R1','`scripts/ctai052/routes.py:300-313 finished`, `scripts/ctai052/rows.py:188-206 finished`',''),
 ('test_f01_every_finished_fetch_and_route_task_has_nothing_to_run','W','seven `plan` children over finished tasks\' real checkpoints (:132-139; 7 parametrized)','an inspection of finished tasks, not of a rule'),
 ('test_f01_every_finished_fetch_and_route_tasks_report_is_current','W','five report `--check` children (:142-146; 5 parametrized)','scripts/ctai050/report.py replays the ledger'),
 ('test_f03_two_releases_merged_into_one_ledger_are_both_carried_by_an_export_cut_after','R2','`scripts/served_release.py:362-388 carries` (reads ledger and exports from the scratch checkout dirs)','2 parametrized; the scratch dirs are tmp_path files, no git'),
 ('test_f03_an_ancestor_standing_before_its_own_count_is_not_carried','R2','`scripts/served_release.py:362-388 carries`',''),
],
'tests/test_review009f2.py': [
 ('test_f04_the_spliced_claims_are_recorded_once_where_the_rater_reads_them','W-data','configs (:63-75)','residue: four named claim ids'),
 ('test_f04_ctai015s_rater_refuses_an_included_spliced_claim','R2','`scripts/ctai015/evidence.py:203-321 build` (builds `common15.Graph`, a real-ledger replay, before the refusal)','36.5 s for a membership check of `refused_claims`'),
 ('test_f04_ctai057s_screen_inherits_the_refusal','R2','same `build`, through `scripts/ctai057/run.py`\'s `ev15`','the inheritance half is config equality (W-data)'),
 ('test_f05_a_staged_copy_not_folded_onto_its_entry_is_not_reported_held','R1','`scripts/ctai062/report.py:236-293 held_md(D)`','its module fixture `rep.data()` (:48-69) reads the real records once'),
 ('test_f05_the_basis_is_the_measure_and_the_floor_not_a_fixed_text','R1','`scripts/ctai062/report.py:236-293 held_md(D)`','7.4 s is the module fixture `data()` landing on this test'),
],
'tests/test_ctai029.py': [
 ('test_restore_puts_back_only_identifiers_and_disposition_on_entries_not_this_tasks','R1','`scripts/ctai029/restore_untouched.py:40-59 edits`',''),
 ('test_no_text_names_the_host_the_entrys_own_route_was_refused_at_and_refuses_others','R1','`scripts/ctai029/no_text.py:32-50 decisions`',''),
 ('test_candidates_keep_a_claim_another_points_entry_says_was_found_here','R1','`scripts/ctai015/candidates.py:95-106 keep_for`',''),
 ('test_selection_skips_works_the_graph_holds_and_takes_each_new_work_once','R2','`scripts/ctai029/search.py:336-362 select` (reads the checkpoint :337 and the 4.75 MB manifest via `known_ids` :287-302)','the test parses the real manifest twice more (:131,148)'),
 ('test_search_sigkill_resume_matches_uninterrupted_and_asks_no_unit_twice','W','`search.py` killed by SIGKILL and resumed in children (:43-69)',''),
 ('test_concept_query_must_name_a_label_its_points_works_carry','R2','`scripts/ctai029/search.py:83-102 units` (reads `concepts_file` :86-88)',''),
],
'tests/test_ctai057.py': [
 ('test_the_rule_and_the_search_settings_are_ctai015s_unchanged','W-data','config equality',''),
 ('test_points_reuse_ctai015_by_reference_and_never_copy','W-data','points files',''),
 ('test_every_cited_range_is_pinned_and_current','W-data','`scripts/ctai057/run.py:111-125 check_pins` over the real tree',''),
 ('test_every_candidate_has_exactly_one_verdict_with_a_reason','W-data','`check_screen` over the real screen',''),
 ('test_an_unread_candidate_is_refused','R2','`scripts/ctai057/run.py:238-262 check_screen` (reads screen.yaml :241)',''),
 ('test_the_screen_is_the_reading_records_projection','W-data','`build_screen` equals committed file',''),
 ('test_a_hash_that_names_no_candidate_is_refused','R2','`scripts/ctai057/run.py:196-235 build_screen` (reads reading.yaml :198)',''),
 ('test_chapter_1s_record_and_page_are_untouched','W','two CTAI-015 `--check` children (:98-101)','duplicates test_ctai015'),
 ('test_every_generated_file_is_current_and_the_pages_load_nothing','W','`scripts/ctai057/run.py check` child (:104-109; main :449-460 rebuilds `c.Graph`)',''),
],
'tests/test_review003f1_ctai009.py': [
 ('test_f02_a_transient_failure_is_asked_again_on_resume_until_max_unit_attempts','R2','`scripts/ctai009/common.py:292-332 Fetcher.get` (checkpoint file + fake calls)',''),
 ('test_f02_an_answer_is_final_and_a_200_without_its_body_is_asked_again','R2','`Fetcher.get` :292-332',''),
 ('test_f02_an_off_allowlist_row_is_asked_again_once_the_allowlist_names_its_host','R2','`Fetcher.get` :292-332',''),
 ('test_f03_a_work_that_is_itself_a_notice_is_not_flagged_as_updated','R1','`scripts/ctai009/report.py:50-77 classify`',''),
 ('test_f03_a_lifted_expression_of_concern_is_reported_lifted_not_standing','R1','`report.py:50-77 classify`',''),
 ('test_f03_an_update_type_outside_the_named_three_renders_and_does_not_raise','R1','`scripts/ctai009/quality_page.py:71-85 notice_kind`',''),
 ('test_f04_the_retraction_sentence_is_computed_from_the_flags_and_the_claims','R1','`scripts/ctai009/report.py:170-310 edges_md(st, T, man)`','14.7 s is two `common.manifest()` reads (4.75 MB yaml) passed as an argument (:185,198)'),
 ('test_f04_the_defects_report_does_not_say_every_release_passes_when_one_failed','R1','`report.py:408-499 defects_md(state)`',''),
 ('test_f04_the_quality_page_states_only_what_its_records_hold','R2','`scripts/ctai009/quality_page.py:86-266 build` (reads its record dir and `common.manifest()` :89)',''),
 ('test_f04_the_authority_part_of_the_sources_check_reads_the_graph_config','R2','`scripts/ctai009/sources.py:96-109 authority_part` (reads the config path it is given)',''),
 ('test_f05_the_ctai009_page_writer_does_not_write_the_shared_quality_page','W-data','paths in config and run.sh',''),
 ('test_f06_the_quality_page_builder_makes_no_request_names_the_retraction_and_has_no_em_dash','R2','`quality_page.py:86-266 build`',''),
 ('test_f06_a_ceiling_stops_the_edges_run_with_exit_3_and_writes_nothing','R2','`scripts/ctai009/edges.py:288-340 main` (manifest read at edges.py:75 before the ceiling)',''),
 ('test_f06_the_fetch_docstring_names_a_test_file_that_exists','W-data','docstring vs tree',''),
 ('test_f07_a_config_without_a_fetch_tunable_stops_by_name','R1','`scripts/ctai009/common.py:80-86 require` (reached through `Fetcher.__init__`)',''),
 ('test_f07_flag_update_types_and_fred_osf_node_are_read_from_the_config','R1','`report.classify`, `scripts/ctai009/sources.py:120-248 checks`',''),
 ('test_f07_every_consumer_config_carries_every_fetch_tunable','W-data','five configs',''),
 ('test_f08_the_undefined_count_counts_table_rows_and_not_prose','R1','`scripts/ctai009/dictionary.py:81-86 undefined_rows`','second half checks docs/data_dictionary.md (W-data)'),
 ('test_f09_a_reference_to_a_merged_survivor_is_an_edge_and_an_unread_work_is_not_isolated','R1','`scripts/ctai009/edges.py:117-177 step1_2` with a stub fetch port',''),
 ('test_f10_the_fred_path_is_outside_the_archive_root_and_one_inside_is_refused','R1','`scripts/ctai009/edges.py:227-237 fred_path`','first half reads the real config (W-data)'),
 ('test_f11_a_fake_row_is_marked_and_a_real_run_does_not_answer_from_it','R2','`common.py:272-291 cached`, `get`',''),
 ('test_f12_a_url_on_an_allowed_host_with_a_scheme_off_the_list_is_not_asked','R2','`Fetcher.get` :292-332',''),
 ('test_f12_a_body_over_max_body_bytes_is_not_kept','W-adapter','`Fetcher.get` against a real local `http.server` (:415-426)',''),
 ('test_f13_duplicate_keys_normalise_dois_and_skip_empty_titles','R1','`scripts/ctai009/defects.py:77-95 shared_keys`',''),
 ('test_f13_a_missing_rerun_log_stops_the_defects_script','R2','`scripts/ctai009/defects.py:37-62 item2`',''),
 ('test_f13_an_empty_weak_topic_set_and_a_failed_csv_read_render_sentences','R1','`report.py:78-94 share_sentence`, `edges_md`','7.5 s is one `common.manifest()` read'),
 ('test_f13_the_release_check_compares_each_class_count','R1','`scripts/ctai009/common.py:123-133 release_row`, `:177-191 release_mismatch`',''),
 ('test_f13_titles_are_escaped_in_markdown_tables','R1','`report.py:39-43 md`',''),
 ('test_f13_a_licence_pattern_does_not_take_no_license_as_a_licence','R1','`scripts/ctai009/sources.py:78-81 licence_found`',''),
 ('test_f13_a_row_asked_with_another_accept_is_not_reused','R2','`common.py:272-291 cached`',''),
 ('test_f13_run_sh_runs_the_scripts_in_their_order','W-data','run.sh text',''),
],
'tests/test_ctai030.py': [
 ('test_a_killed_pilot_pass_resumes_to_the_same_result_with_no_unit_asked_twice','W','`scripts/ctai030/pilot30.py first` killed by SIGKILL and resumed (:49-83)','copy of test_ctai014\'s kill test; each child imports `links` (ledger replay)'),
 ('test_the_protocol_is_ctai014s_prompt_and_roles','W-data','configs (:86-95)',''),
 ('test_agreement_figures_are_the_published_formulas','R1','`scripts/ctai030/pilot30.py:68-107 agreement`',''),
],
}
ORDER=list(C)
out=[]
grand=collections.defaultdict(lambda:[0,0.0])
summary=[]
for f in ORDER:
    tests=by[f]
    used=set()
    rows=[]
    per=collections.defaultdict(lambda:[0,0.0])
    for name,cls,where,note in C[f]:
        hit=[(n,t) for n,t in tests if n==name or n.startswith(name+'[')]
        assert hit, (f,name)
        for n,_ in hit: used.add(n)
        s=sum(t for _,t in hit)
        rows.append((name+(f' [x{len(hit)}]' if len(hit)>1 or hit[0][0]!=name else ''),round(s,2),cls,where,note))
        top='W' if cls.startswith('W') else cls
        per[cls][0]+=len(hit); per[cls][1]+=s
        grand[cls][0]+=len(hit); grand[cls][1]+=s
    left=[n for n,_ in tests if n not in used]
    assert not left,(f,left)
    out.append(f"### `{f}` ({len(tests)} tests, {sum(t for _,t in tests):.2f} s)\n")
    out.append("| test | gate s | class | where the rule lives | note |\n|---|---:|---|---|---|")
    for r in rows:
        out.append(f"| `{r[0]}` | {r[1]:.2f} | {r[2]} | {r[3]} | {r[4]} |")
    out.append("")
    summary.append((f,len(tests),{k:(v[0],round(v[1],2)) for k,v in per.items()}))
cls_order=['R1','R2','W','W-data','W-adapter']
tab=["| file | tests | " + " | ".join(f"{c} n / s" for c in cls_order)+" |","|---|---:|"+"---:|"*len(cls_order)]
for f,n,per in summary:
    tab.append(f"| `{f}` | {n} | "+" | ".join(f"{per[c][0]} / {per[c][1]:.2f}" if c in per else "0 / 0" for c in cls_order)+" |")
tot_n=sum(v[0] for v in grand.values()); tot_s=sum(v[1] for v in grand.values())
tab.append(f"| **total** | {tot_n} | "+" | ".join(f"{grand[c][0]} / {grand[c][1]:.2f}" for c in cls_order)+" |")
tab.append(f"| share of seconds | | "+" | ".join(f"{100*grand[c][1]/tot_s:.1f} %" for c in cls_order)+" |")
open('/tmp/sel189/job3_tables.md','w').write("\n".join(out))
open('/tmp/sel189/job3_summary.md','w').write("\n".join(tab)+"\n")
print("\n".join(tab)); print(tot_n, round(tot_s,2))
