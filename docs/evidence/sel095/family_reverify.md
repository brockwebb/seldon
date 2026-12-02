# SEL-095: the families of SEL-089's structural FAILs, re-verified as families (AD-036-R7, R40)

**Input:** `docs/evidence/sel095/families.json` (`scripts/sel095/families.py ../../../..`): every SEL-089 verdict (newest per unit) whose every problem is a `missing:` problem, resolved to its family root by `prior_art.family_root`. **Run:** `scripts/sel089/verify_all.py ../../../.. --census docs/evidence/sel095/families.json --config scripts/sel095/reverify.yaml`, one recorded `seldon prior-art verify` per family root in its own repository, with this branch's code; each row of `reverify_checkpoint.jsonl` carries the ledger event id and the commit. **No verdict was waived; no note's text was edited; 0 model calls.**

**Count.** SEL-089's RESULT says 42 structural FAILs; its own checkpoint by its own definition (no `## Prior art` section, or no `### External` / `### Internal` subsection) holds **44**: squiddy has 6, not 2 (DN-034, DN-041 and DN-035's two addenda miss only the subsections). All 44 are re-verified here.

**Outcome:** 25 families; 14 PASS, 11 FAIL. **23 of the 44 notes are cleared** (their family passes for its current bytes); 21 are not.

| repository | notes | cleared | families | family pass |
|---|---|---|---|---|
| ai-readiness-kg | 13 | 0 | 4 | 0 |
| factory | 1 | 1 | 1 | 1 |
| hazbrief-mcp | 22 | 21 | 13 | 12 |
| seldon | 2 | 0 | 2 | 0 |
| squiddy | 6 | 1 | 5 | 1 |

## ai-readiness-kg

### `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal.md`: family FAIL (event `aa9b4dd5e162449d99e07e9103cf849f`, sha256 `54164bab33ed`, 3 addenda and errata read)

- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_01.md`: old FAIL event `ab2b987308c8473f91e2402e6bfa10ed` (missing: no `## Prior art` section (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_02.md`: old FAIL event `ee0d8a1bb29547fa9b097a3610ac26b7` (missing: no `## Prior art` section (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-005_reorientation_the_framework_is_the_goal_ADDENDUM_03.md`: old FAIL event `3c0c26def1ac4ae88731c2684b560507` (missing: no `## Prior art` section (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `## Prior art` section (AD-036-R1)

### `docs/design/2026-09-15_DN-006_standing_dispatcher.md`: family FAIL (event `9e3b756df7d5463eba516e8a69c535bf`, sha256 `a928ef3fc773`, 8 addenda and errata read)

- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_01.md`: old FAIL event `aead22f91b7c4e2395583d027313c692` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_02.md`: old FAIL event `6c12c134d7214097ac7fc445fd1be5bc` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_03.md`: old FAIL event `5ebf1ad0478e4ed682fa652eca268960` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_04.md`: old FAIL event `b27bc1ad75164fa48755fe3293989ad6` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_05.md`: old FAIL event `4a20d956c9cd443bb2d9be5cd3f6fd43` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_06.md`: old FAIL event `c9122fc66e4947f0b18fa59c6d500e0d` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_07.md`: old FAIL event `2ca28fe0c3384b38bdd8c7295c0f553b` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- `docs/design/2026-09-15_DN-006_standing_dispatcher_ADDENDUM_08.md`: old FAIL event `b98dcf04bb9344379f3d8a2f696f0be7` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `### External` subsection (AD-036-R1)
  - missing: no `### Internal` subsection (AD-036-R1)

### `docs/design/2026-10-04_DN-011_dcat_us_3_intake.md`: family FAIL (event `3a146bb59cf643ae8314f181d17fc818`, sha256 `39d454722927`, 1 addenda and errata read)

- `docs/design/2026-10-04_DN-011_dcat_us_3_intake_ADDENDUM_01.md`: old FAIL event `3a6bafb196f546b1a8374ed53157f1a6` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `### External` subsection (AD-036-R1)
  - missing: no `### Internal` subsection (AD-036-R1)

### `docs/design/2026-10-06_DN-013_parallelism_known_endpoints_and_prose.md`: family FAIL (event `ca64f96efbea458aa1498e17a3b8bea0`, sha256 `0f7686da725c`, 1 addenda and errata read)

- `docs/design/2026-10-07_DN-013_ADDENDUM_01_split_r1_and_r3_premise.md`: old FAIL event `e57372e105bf40cba13aeee102989be9` (missing: no `## Prior art` section (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `### External` subsection (AD-036-R1)
  - missing: no `### Internal` subsection (AD-036-R1)


## factory

### `docs/design/2026-11-30_DN-010_what_fct10_settled_a_missing_piece_is_work_he_is_one_node_stops_by_stakes_and_the_disk.md`: family PASS (event `074702f7185b404cbcf92af6252f7243`, sha256 `1d04c5e38781`, 1 addenda and errata read)

- `docs/design/2026-11-30_DN-010_what_fct10_settled_a_missing_piece_is_work_he_is_one_node_stops_by_stakes_and_the_disk.md` (no single base under the design directory: judged as itself): old FAIL event `e49d341718cc4febb955a25a8ec4c348` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> **cleared**


## hazbrief-mcp

### `docs/design/2026-10-20_DN-005_tool_build_order.md`: family PASS (event `0d517acd8a18408ebba19859ddb17652`, sha256 `6388adf9376b`, 1 addenda and errata read)

- `docs/design/2026-11-03_DN-005_ADDENDUM_00_the_licence_route_is_the_kits_text_record_revision.md`: old FAIL event `801bd5e395a5434a824c41788a8263ea` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-10-24_DN-008_what_a_no_verdict_means_and_does.md`: family PASS (event `829dabddba3341a28ce7f29b4730eaa1`, sha256 `7ae62654708b`, 1 addenda and errata read)

- `docs/design/2026-10-24_DN-008_ADDENDUM_00_v2_measured_not_served.md`: old FAIL event `196b572db8f447858243e08a89740ae1` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-10-25_DN-009_the_application_and_its_roadmap.md`: family PASS (event `1eafc0d708bc433da3f6bfbcc4babaeb`, sha256 `6bdbcb9a1b10`, 6 addenda and errata read)

- `docs/design/2026-10-25_DN-009_ADDENDUM_00_e4_moved_up_deck_demoted_tevv_parked.md`: old FAIL event `f377f8c54b0842b2a6d7efa640082753` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-10-25_DN-009_ADDENDUM_01_deck_parked_brief_verdict_data_layer_first.md`: old FAIL event `d3572094255c484eaf517bc9b1b57cce` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-11-01_DN-009_ADDENDUM_02_e6_timing_amended_by_dn018_and_the_puff_disclosed.md`: old FAIL event `0e388f06516f4d97ae0954de06040a7f` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-11-04_DN-009_ADDENDUM_03_the_modelled_tier_moves_up_the_brief_becomes_live_and_weather_is_a_layer.md`: old FAIL event `b6c901996c52488589cc3654ca41a35e` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-11-04_DN-009_ADDENDUM_04_erratum_the_1991_evaluation_and_slabs_licence_and_the_order_to_submission.md`: old FAIL event `e372b9bb59fa402ea44c45a3fe12b60c` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-11-06_DN-009_ADDENDUM_05_the_standing_band_is_ten_million_tokens_for_the_submission_window_and_the_manifest_logs_every_rejection.md`: old FAIL event `e7e197c82e644c5fb3efe4215b30dc0a` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-10-25_DN-010_evidence_store_and_labels.md`: family PASS (event `c3a78b1dfa9d4d9dab3032ec73a8f7ab`, sha256 `d096e422cdec`, 1 addenda and errata read)

- `docs/design/2026-10-25_DN-010_ADDENDUM_00_caller_supplied_values.md`: old FAIL event `4c78bf6fd16f4cfb967017c99dc346b7` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-10-25_DN-011_the_orchestrator_and_its_harness.md`: family PASS (event `ac52d6b80a43411e99c9f43a1c705426`, sha256 `6276260e405b`, 1 addenda and errata read)

- `docs/design/2026-10-25_DN-011_ADDENDUM_00_d3_as_built.md`: old FAIL event `6616eae1f8df4e69b030d252832cfff2` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-10-25_DN-012_the_workbench_who_it_is_for_and_what_it_shows.md`: family PASS (event `42956638e34a449faf3e020ea9345ebf`, sha256 `4fa6991d15c1`, 3 addenda and errata read)

- `docs/design/2026-10-25_DN-012_ADDENDUM_00_what_the_held_sources_say.md`: old FAIL event `5d0518beb5804d22bad40af568b7f2d9` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-10-27_DN-012_ADDENDUM_01_data_first_the_brief_is_assembly.md`: old FAIL event `b9b90ec3530247e3b842958ed92c39f8` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-10-30_DN-012_ADDENDUM_02_prior_art_before_the_display_design_and_four_conduct_corrections.md`: old FAIL event `2310c06ef4aa44a3af8d16c6b3660e76` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-10-26_DN-013_a_location_is_a_shape_with_a_derivation_and_an_accuracy.md`: family PASS (event `2e3c4865da1c49729d735ead4d2eea0d`, sha256 `91d4228a76a6`, 1 addenda and errata read)

- `docs/design/2026-10-26_DN-013_ADDENDUM_00_what_the_held_sources_say.md`: old FAIL event `3ac732638f9e4ce2af22871faedcd4bc` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-10-27_DN-016_weather_over_the_response_window_radar_forecast_and_stability_class_as_data.md`: family PASS (event `025e4565310844e8983ac261def22339`, sha256 `b47b01dd31bc`, 1 addenda and errata read)

- `docs/design/2026-10-27_DN-016_ADDENDUM_00_what_the_held_sources_say_about_the_stability_class.md`: old FAIL event `19ed58d3bcd5479aacb3f86a8b57185b` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-10-28_DN-017_low_ground_probe_before_use_and_the_sunset_hour.md`: family FAIL (event `9a3a202278d44f4bb5d9d807650a9e6c`, sha256 `589e487b1045`, 1 addenda and errata read)

- `docs/design/2026-10-28_DN-017_ADDENDUM_00_the_external_references_are_held_or_reference_only.md`: old FAIL event `f620c7a7f2a04d4aad1ea058cccde2f1` (missing: no `## Prior art` section (AD-036-R1)) -> still FAIL
- family problems:
  - docs/design/2026-10-28_DN-017_low_ground_probe_before_use_and_the_sunset_hour.md:219 library receipt release_unavailable: release_unavailable: release sha256:99984ba3da90... cannot be rebuilt: the `index:` block of /Users/brock/GitHub/squiddy/graphs/library/extract/control.yaml at edd5d5d66bf2 differs from today's; the release ranked under other parameters; rows missing from the current release library_graph_20261110_sq133r_b.r1_2026-11-13.json: lesson:2026-02-22_arXiv_2503_20020#p45:698:641-776, lesson:2026-02-22_arXiv_2503_20020#p45:701:800-943

### `docs/design/2026-10-28_DN-018_a_first_order_puff_beside_the_erg_footprint_routed_by_material_class.md`: family PASS (event `843bebb547c249b0a888635fb6f2a8c5`, sha256 `ffab222beaa9`, 1 addenda and errata read)

- `docs/design/2026-10-28_DN-018_ADDENDUM_00_the_sources_held_the_engine_premise_corrected_and_the_quantity_is_given_not_defaulted.md`: old FAIL event `c7fb6df011514f6484d8a1c104d08bdb` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**

### `docs/design/2026-11-04_DN-020_the_dense_gas_tier_slab_first_a_source_term_from_the_container_and_a_models_container_beside_the_server.md`: family PASS (event `dd3e37bc83734514944bee8d801d79a0`, sha256 `e82a48b7c09c`, 3 addenda and errata read)

- `docs/design/2026-11-06_DN-020_ADDENDUM_00_a_python_slab_is_tried_before_the_fortran_container_and_a_ports_tolerance.md`: old FAIL event `de024e9767ad4db3aa8e47eaf6433041` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-11-06_DN-020_ADDENDUM_01_four_classes_not_one_a_footprint_per_class_a_level_of_concern_per_class_and_the_fixtures_carry_quantities.md`: old FAIL event `5ec99e9520c242b99fd3367dbf947018` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- `docs/design/2026-11-06_DN-020_ADDENDUM_02_any_material_not_a_seed_set_properties_resolved_at_runtime_every_guide_routed_and_the_fixtures_are_demonstrations.md`: old FAIL event `8c61017c4227467db1599440353be2f6` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- ledger line not committed by the verify: `lease_held` (the standing dispatcher's reconcile commits it, AD-038-R1)

### `docs/design/2026-11-11_DN-027_the_operators_review_of_2026-11-11_what_was_decided_and_which_task_carries_each_decision.md`: family PASS (event `7d5cd84a4d0f4d4186116ef19701a0b5`, sha256 `c3abd7973ab1`, 1 addenda and errata read)

- `docs/design/2026-11-11_DN-027_ADDENDUM_00_a_proposed_answer_on_the_harm_bands_aegl_tiers_matched_to_exposure_duration_not_adopted.md`: old FAIL event `d1733fc61f8f4b8db8e23495da51299a` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- ledger line not committed by the verify: `dirty_before_this_run` (the standing dispatcher's reconcile commits it, AD-038-R1)

### `docs/design/2026-11-12_DN-026_one_engine_per_release_by_the_held_criterion_and_one_cloud_drawn_by_health_effect_level.md`: family PASS (event `afa5eb7c42704b42a58fe80f3cd488f2`, sha256 `5d743b106e96`, 1 addenda and errata read)

- `docs/design/2026-11-12_DN-026_ADDENDUM_00_the_display_science_hbd147_names_for_the_levels_colours_and_patterns.md`: old FAIL event `30ee506fe8114fd799f85b8e005ee535` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- ledger line not committed by the verify: `dirty_before_this_run` (the standing dispatcher's reconcile commits it, AD-038-R1)


## seldon

### `docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture.md`: family FAIL (event `8060db3dc2fe455098d3d9f17f550a75`, sha256 `4ac42d8885d2`, 1 addenda and errata read)

- `docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors.md`: old FAIL event `408a00aae19f41609b67a2640a1f1500` (missing: no `## Prior art` section (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `## Prior art` section (AD-036-R1)

### `docs/design/seldon_architectural_decisions.md`: family FAIL (event `04bd6b82b9974e769c6e59d95e7b1c7b`, sha256 `72ff377f7b40`, 1 addenda and errata read)

- `docs/design/seldon_architectural_decisions_erratum_01_saga_doi.md`: old FAIL event `567eb39911a1477f8f06be88e515e6a3` (missing: no `## Prior art` section (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `## Prior art` section (AD-036-R1)


## squiddy

### `docs/design/2026-10-01_DN-034_licence_recorded_always_enforced_at_distribution.md`: family FAIL (event `9960314beff047a9be05cd723c865f82`, sha256 `e2a338644b1f`, 1 addenda and errata read)

- `docs/design/2026-11-26_DN-034_ADDENDUM_01_a_private_graph_takes_free_copies_and_a_new_graph_is_private.md`: old FAIL event `00cf2af59e2d424ba8c17fdd6bdfd35c` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `### External` subsection (AD-036-R1)
  - missing: no `### Internal` subsection (AD-036-R1)
- ledger line not committed by the verify: `dirty_before_this_run` (the standing dispatcher's reconcile commits it, AD-038-R1)

### `docs/design/2026-10-02_DN-035_seed001_measured_mapping_context_screen_disk.md`: family FAIL (event `4ca69097b589415dbde75c6e75ee72ec`, sha256 `2fe468eba301`, 2 addenda and errata read)

- `docs/design/2026-11-29_DN-035_ADDENDUM_01_a_node_may_have_its_own_disk_floor_and_a_measured_need_is_proposed.md`: old FAIL event `57e0bb555f064c2eadc5134235770430` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- `docs/design/2026-12-01_DN-035_ADDENDUM_02_the_kits_default_floor_is_15_gb_on_the_operators_word.md`: old FAIL event `6ba37d4fbd8144d49663039fe3166fef` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `### External` subsection (AD-036-R1)
  - missing: no `### Internal` subsection (AD-036-R1)
- ledger line not committed by the verify: `dirty_before_this_run` (the standing dispatcher's reconcile commits it, AD-038-R1)

### `docs/design/2026-10-03_DN-041_decisions_outrank_derived_fields_gates_cheap_first_report_all.md`: family FAIL (event `16151ee4be7f4555ae19600c55827b1a`, sha256 `e8a2dcee6b92`, 1 addenda and errata read)

- `docs/design/2026-11-26_DN-041_ADDENDUM_01_a_decision_row_is_captured_once_and_a_direct_decision_is_ordered_after_it.md`: old FAIL event `88201328fdfa45fda416d870e528f123` (missing: no `### External` subsection (AD-036-R1); missing: no `### Internal` subsection (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `### External` subsection (AD-036-R1)
  - missing: no `### Internal` subsection (AD-036-R1)
- ledger line not committed by the verify: `dirty_before_this_run` (the standing dispatcher's reconcile commits it, AD-038-R1)

### `docs/design/2026-11-15_DN-062_the_no_unasked_model_call_check_reads_the_pass_s_own_run.md`: family PASS (event `7c70fb6ad1e44889b7e9a4481b783b0c`, sha256 `33ea39b2bac6`, 1 addenda and errata read)

- `docs/design/2026-11-15_DN-062_ADDENDUM_01_the_escaping_test_errors_by_name_and_the_keys_are_set_before_the_pass.md`: old FAIL event `d6225ad870f94d0dbbbc0c02e4a20fdf` (missing: no `## Prior art` section (AD-036-R1)) -> **cleared**
- ledger line not committed by the verify: `lease_held` (the standing dispatcher's reconcile commits it, AD-038-R1)

### `docs/design/2026-11-29_DN-027_ADDENDUM_01_kit_changed_fires_only_when_the_graphs_re_render_would_differ.md`: family FAIL (event `2eadb68e335f44b8a9b334ca34708d4c`, sha256 `459b6d2eeb2b`, 0 addenda and errata read)

- `docs/design/2026-11-29_DN-027_ADDENDUM_01_kit_changed_fires_only_when_the_graphs_re_render_would_differ.md` (no single base under the design directory: judged as itself): old FAIL event `56155b192d05447e8dc66aaf99dc0f44` (missing: no `## Prior art` section (AD-036-R1)) -> still FAIL
- family problems:
  - missing: no `## Prior art` section (AD-036-R1)
- ledger line not committed by the verify: `dirty_before_this_run` (the standing dispatcher's reconcile commits it, AD-038-R1)
