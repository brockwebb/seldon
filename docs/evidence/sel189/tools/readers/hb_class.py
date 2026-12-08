"""Job 2: class each test function of the costliest 10 files R1 / R2 / W.
Functions with >= 5 s were read and classed by hand (OVR); the rest by a rule on the
calls in their body (see RULE below), which the reading spot-checked."""
import ast, json, re, collections, sys
rows = json.load(open('/tmp/sel189/hb_rows.json'))
reach = {(r[0], r[1]): r for r in json.load(open('/tmp/sel189/hb_reach2.json'))}
secs = collections.defaultdict(list)
for f, n, s, p in rows:
    secs[(f, re.sub(r'\[.*', '', n).split('@')[0])].append(s)
FILES = ['test_hb131_panels', 'test_hb141_checklist', 'test_hb158_less_at_once', 'test_hb155_siting',
         'test_hb189_night_clock', 'test_hb154_shell', 'test_hb132_load_read', 'test_brief',
         'test_hb130_event_stream', 'test_hb172_stable_layer_rerecord']
W_CALLS = re.compile(r'^(?:_client|_run|_finished|_serve|_dom|_probe|_driven|_data|_chrome|_build|_replay|_served|_record_route_matches_the_log|_ask|_git_base_held|_fake_run|run_chrome|dump_live|TestClient)$|^web\.(?:create_app|BriefRun)$|^subprocess\.')
STORE_CALLS = re.compile(r'^(?:_replayed|_brief|_view|R\.brief|R\.replayed)$')
SRC_MOD = re.compile(r'^(checklist|layers|render|data_sources|load_read|model_author|siting|derive|threat|web|SC|F|D|D_layers|AG|bp|P|L|S|cli|catalog|tool|R)\.[a-z_]+')
OVR = {
 # hb131
 'test_the_panel_is_the_alert_events_minus_the_withdrawn_in_kind_order': ('R1', '`checklist.items` (checklist.py:60) via `panel()`; seconds are the store replay charge'),
 'test_a_cue_line_a_later_settle_drops_is_withdrawn': ('R2', '`alert_changes` closure in `assemble` (orchestrator.py:733-863); fresh patched replay'),
 'test_the_record_route_opens_each_record_with_the_logs_fields': ('W', '/record route; `web.record_json` (web.py:902) is R1 underneath'),
 'test_a_record_is_served_while_the_run_is_live': ('W', 'record route against `BriefRun.live` mid-run'),
 'test_the_report_is_the_ics201_and_its_appendix_from_the_blackboard': ('W', '/report route'),
 'test_an_answer_citing_a_receipt_outside_the_record_set_is_refused': ('R1', '`model_author.check_answer` (model_author.py:296-343); test drives /ask over a fresh live run'),
 'test_an_answer_carrying_a_number_no_record_holds_is_refused': ('R1', '`model_author.check_answer` (model_author.py:296-343); fresh live run'),
 'test_a_tool_or_a_view_the_brief_does_not_have_is_refused': ('R1', '`check_answer`/`_check_view`/`parse_answer` (model_author.py:280-370); three fresh live runs'),
 'test_an_answer_carries_each_sentences_receipt_in_d4_form': ('R1', '`check_answer` + `BriefView.input` (model_author.py:182,296); fresh live run'),
 'test_not_in_this_brief_names_the_tool_that_would_gather_it': ('R1', '`check_answer` (model_author.py:296); fresh live run'),
 'test_a_view_proposal_is_a_layer_or_an_hour_the_page_has': ('R1', '`_check_view` (model_author.py:345-370); two fresh live runs'),
 'test_every_call_is_recorded_and_a_replay_answers_with_no_call': ('R2', '`ModelAuthor.call` record/replay (model_author.py:513-587); three fresh live runs'),
 'test_the_box_is_read_only_by_construction': ('W', 'the app\'s POST route set'),
 'test_the_twenty_recorded_questions_replay_with_no_call': ('W', 'evidence tool `record_questions.py --check`; xfail(strict) STALE_CSX_EVIDENCE: 46.7 s spent on an expected failure'),
 'test_a_killed_recording_resumes_to_the_uninterrupted_output': ('W', 'SIGKILL and resume in subprocesses (standards s.15 rule 8)'),
 # hb141
 'test_the_checklist_is_the_alert_events_minus_withdrawals_grouped_by_kind': ('R1', '`checklist.items` (checklist.py:60); seconds are the store replay charge'),
 'test_a_check_round_trips_through_the_stream_and_a_replay': ('R2', '`BriefRun.operator` + `_put_back` (web.py:331-390); two fresh live runs'),
 'test_a_check_mid_run_keeps_every_alert_id_and_withdrawal': ('R2', '`BriefRun._on_event`/`_put_back` (web.py:331-369); a fresh patched replay plus a live run'),
 'test_a_check_naming_no_item_is_refused': ('R2', '`BriefRun.operator` (web.py:371-382) over `checklist.item_ids` (checklist.py:128); fresh live run'),
 'test_checking_gates_nothing': ('W', '/page before and after a tick'),
 'test_the_replay_banner_is_on_a_replayed_serve_and_off_a_live_one': ('W', 'shell banner on two serves'),
 'test_each_panel_is_its_sections_slice_byte_for_byte': ('R1', '`checklist.panels` (checklist.py:252) over `render.page_parts` computed per test'),
 'test_the_panels_route_serves_the_static_slices': ('W', '/panels route; fresh live run'),
 'test_report_route_runs_with_no_checks_file': ('W', '/report route; fresh live run'),
 # hb158
 'test_every_empty_layer_reason_is_held_to_a_rule': ('R1', '`layers.empty_disposition` (layers.py:3644) + `layers.build` per test; seconds mostly the store charge'),
 'test_the_mcp_table_equals_the_evidence_logs_server_and_tool_calls': ('W', '/sources route; `data_sources.calls_from_events` (data_sources.py:478) is R1 underneath'),
 'test_rows_are_one_line_at_1440': ('W', 'headless Chrome over a fresh live run (`_probe`, cached per size)'),
 'test_the_tabs_sit_on_one_line_at_1280': ('W', 'headless Chrome over a fresh live run'),
 'test_a_late_arrival_is_marked_and_counted_on_the_strip': ('W', 'headless Chrome over a fresh live run'),
 'test_each_layer_gap_is_a_data_gaps_item_worded_the_same': ('R1', '`render.layer_gaps`'),
 # hb155
 'test_the_committed_pack_is_what_the_builder_derives': ('R1', '`build_packs.build_packs` (scripts) re-derived'),
 'test_on_the_pair_three_points_outside_every_drawn_hazard_and_the_sweep': ('R1', '`siting.exclusion`/`siting.inside` (siting.py:135); seconds are a fresh live run per brief (module @cache `_brief`, test_hb155_siting.py:45-56), not the store'),
 'test_a_moved_point_round_trips_through_the_stream_and_a_replay': ('R2', '`BriefRun.site` + `_put_back_other` (web.py:249-286, 351-360); two fresh live runs'),
 'test_a_point_moved_into_the_exclusion_raises_its_warning_naming_the_layer': ('R2', '`BriefRun._site_follow` (web.py:206-247) over `siting.move` (siting.py:769); fresh live run'),
 'test_a_wind_record_change_marks_the_points_review_and_a_time_step_does_not': ('R2', '`BriefRun._site_follow` review branch (web.py:240-247); two fresh live runs'),
 'test_a_radius_step_in_hand_makes_no_request_and_one_not_in_hand_reads_not_recorded': ('R2', '`BriefRun.area` (web.py:288-313) + /area route (web.py:1320-1335); fresh live run'),
 'test_the_radius_event_round_trips_through_a_replay': ('R2', '`BriefRun.area` + `_put_back_other` (web.py:288-325, 351-360); two fresh live runs'),
 'test_a_live_step_past_the_data_reads_that_box_and_sends_the_facilities': ('R2', '`BriefRun.area` live branch (web.py:311-316); fresh live run'),
 'test_the_site_route_refuses_what_is_not_a_move': ('R2', '`BriefRun.site` validation (web.py:258-267) + /site route (web.py:1294-1317); fresh live run'),
 'test_the_live_block_moves_a_point_from_a_listed_candidate': ('W', 'headless Chrome over a fresh live run'),
 # hb189
 'test_every_dense_brief_has_a_stable_hour_in_its_horizon': ('R1', '`derive.stability_hours` (derive.py:2903) read off `brief.derived`; seconds are the store charge'),
 'test_no_count_is_lower_than_the_moving_clouds_own': ('R1', '`threat.build` (threat.py:403) computed per test'),
 'test_every_timed_row_is_from_the_run_and_says_its_setting': ('R1', '`threat.build` (threat.py:403) computed per test'),
 # hb154
 'test_the_document_never_scrolls_and_the_regions_sit_in_one_row': ('W', 'headless Chrome over a fresh live run'),
 'test_the_banner_stays_on_screen_with_columns_collapsed_and_at_phone_width': ('W', 'headless Chrome over a fresh live run'),
 'test_each_collapse_button_toggles_and_the_collapsed_checklist_counts_unticked': ('W', 'headless Chrome over a fresh live run'),
 'test_the_head_route_names_the_material_container_place_time_and_wind': ('W', '/head route; fresh live run'),
 'test_the_sources_route_serves_the_table_and_adds_no_call': ('W', '/sources route; fresh live run'),
 'test_the_print_view_is_the_ics201_under_the_exercise_banner': ('W', 'Chrome print to PDF over a fresh live run'),
 'test_at_phone_width_the_regions_stack_and_a_plain_wheel_scrolls_the_page': ('W', 'headless Chrome over a fresh live run'),
 'test_below_the_collapse_width_the_layers_start_collapsed': ('W', 'headless Chrome over a fresh live run'),
 'test_a_tab_opens_the_body_to_its_share_and_hide_closes_it': ('W', 'headless Chrome over a fresh live run'),
 'test_the_static_page_carries_the_data_sources_annex': ('R1', '`data_sources.rows`/`table_html` (data_sources.py:81,587)'),
 'test_the_commanders_report_carries_the_data_sources_annex': ('R1', '`data_sources.annex_html` (data_sources.py:621), `render.report_html`'),
 # hb132
 'test_every_committed_brief_keeps_its_numbers_and_receipts_in_every_section': ('R1', '`load_read.held` (load_read.py:274); seconds are the store charge'),
 'test_the_live_stream_and_the_static_page_carry_the_same_read': ('W', 'one fresh replay\'s stream against its page (the replay is the subject)'),
 'test_a_seeded_duplicate_is_cut_in_the_stream_and_the_page_alike': ('R2', '`publish` applying `load_read.apply_text` inside `assemble` (orchestrator.py:865-899); fresh seeded run'),
 'test_the_commanders_report_prints_the_ics201_sections_text_after_the_cuts': ('R1', '`render.report_html`'),
 'test_a_cut_made_to_the_ics201_section_is_made_to_the_report_too': ('R1', '`load_read.apply_cuts` + `render.report_html`'),
 # test_brief
 'test_each_committed_brief_equals_a_fresh_replay_build': ('W', 'golden master: `cli.main --replay` end to end, byte-equal to docs/briefs/<sid>'),
 # hb130
 'test_a_replayed_briefs_event_sequence_is_the_same_on_two_runs': ('W', 'determinism of two whole fresh replays'),
 'test_every_sections_last_fragment_is_the_static_pages_byte_for_byte': ('R1', '`render.page_html` over the stored events'),
 'test_the_cue_alerts_are_the_cue_blocks_lines_in_order': ('R1', '`layers.cue_lines` (layers.py:3558)'),
 'test_a_degraded_channel_streams_its_state_and_the_d2_label': ('W', '/events route'),
 'test_the_seeded_two_winds_brief_streams_its_map_degraded_naming_both_winds': ('R2', '`degrade_two_winds` in `assemble` (orchestrator.py:923-936) over `wind_record.check`; fresh patched replay'),
 'test_a_map_degraded_after_the_derivations_settles_again': ('R2', '`degrade_two_winds` + `publish` in `assemble` (orchestrator.py:865-936); fresh patched replay + live run'),
 'test_the_sse_route_streams_the_replay_with_no_network_and_no_call': ('W', '/events SSE route; fresh live run'),
 'test_a_reconnect_with_last_event_id_is_sent_what_follows': ('W', 'SSE Last-Event-ID via `BriefRun.follow` (web.py:420-437); fresh live run'),
 'test_an_author_with_its_own_text_streams_narrative_and_noauthor_none': ('R2', 'narrative emission in `publish` (orchestrator.py:890-899); fresh replay with an author'),
 'test_the_committed_events_evidence_is_a_fresh_replays': ('W', 'evidence tool over the stored events'),
 # hb172
 'test_every_record_is_named_by_its_request_and_rederives_from_its_response': ('R1', '`scichem.derive` (scichem.py:1378) on each held record (73 records, genuine compute)'),
 'test_the_records_before_and_after_rederive': ('W', 'evidence tool over git history (`_git_base_held`)'),
 'test_the_night_timelines_before_and_after_rederive': ('W', 'evidence tool over git history'),
 'test_the_stable_class_table_rederives': ('R1', 'evidence tool `rows`/`render`'),
}

def rule_class(calls):
    if any(W_CALLS.search(c) for c in calls):
        return 'W', 'drives a route, a run, Chrome or a subprocess'
    src = [c for c in calls if SRC_MOD.search(c) and not c.startswith(('R.', 'L.config', 'cli.load_scenario'))]
    if src:
        return 'R1', ', '.join(f'`{c}`' for c in sorted(src)[:2])
    if any(STORE_CALLS.search(c) for c in calls):
        return 'R2', 'a property of `assemble`\'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function'
    return 'R1', 'committed artifact or config read (no code path but a read)'

out = []; summary = []
for name in FILES:
    rel = f'tests/{name}.py'
    tree = ast.parse(open(f'/Users/brock/GitHub/hazbrief-mcp/{rel}', encoding='utf-8').read())
    tbl = []; agg = collections.defaultdict(lambda: [0, 0, 0.0])
    for node in tree.body:
        if not (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_')):
            continue
        calls = set()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call):
                fn = sub.func; parts = []
                while isinstance(fn, ast.Attribute):
                    parts.append(fn.attr); fn = fn.value
                if isinstance(fn, ast.Name):
                    parts.append(fn.id); calls.add('.'.join(reversed(parts)))
        v = secs.get((rel, node.name), [])
        s = sum(v)
        if node.name in OVR:
            c, why = OVR[node.name]; how = 'read'
        else:
            c, why = rule_class(calls); how = 'rule'
            if s >= 5:
                how = 'rule (UNREAD >=5 s)'
        kinds = ','.join(reach.get((rel, node.name), [0]*6)[4] or []) if (rel, node.name) in reach else ''
        tbl.append((node.lineno, node.name, len(v), s, c, why, how, kinds))
        a = agg[c]; a[0] += 1; a[1] += len(v); a[2] += s
    out.append((rel, tbl, agg))
for rel, tbl, agg in out:
    print(f'\n#### `{rel}`\n')
    print('| class | functions | tests | seconds |\n|---|---:|---:|---:|')
    for c in ('R1', 'R2', 'W'):
        a = agg.get(c, [0, 0, 0.0])
        print(f'| {c} | {a[0]} | {a[1]} | {a[2]:.1f} |')
    print('\n| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |\n|---:|---|---:|---:|---|---|---|---|')
    for ln, nm, n, s, c, why, how, kinds in sorted(tbl, key=lambda t: -t[3]):
        print(f'| {ln} | `{nm}` | {n} | {s:.1f} | {c} | {why} | {how} | {kinds} |')
print('\n#### All ten files\n\n| class | functions | tests | seconds |\n|---|---:|---:|---:|')
tot = collections.defaultdict(lambda: [0, 0, 0.0])
for rel, tbl, agg in out:
    for c, a in agg.items():
        for i in range(3): tot[c][i] += a[i]
for c in ('R1', 'R2', 'W'):
    a = tot[c]; print(f'| {c} | {a[0]} | {a[1]} | {a[2]:.1f} |')
