All three notes now pass `seldon prior-art verify`, and so do the three new addenda that complete them. Nothing held contradicts AD-032-R1, the only ruling among them; no ruling was changed and no committed note was edited. Held work does disagree with two details of the cc5 erratum (not rulings), recorded in its new addendum and below: the held KG-LLM title page names six authors where the erratum names seven, and the held PVLDB reference line gives 2022 where the erratum gives 2021.

# RESULT: SEL-094, the design notes and addenda whose prior-art verdict is FAIL (3) get a passing one

Recall used: seldon:2026-12-01_SEL-082_ad034_addendum_19_gets_its_prior_art_verdict_from_held_work_so_sel081_which_it_governs_can_launch_RESULT. Its RESULT set the form followed here: mark each unsupported external item "from recall, not held; not relied on", keep every receipt (including empty ones) in evidence files, and let verify commit the ledger before the addendum commit. The other seven hits were read and did not change the approach.

Spend: 196,724 tokens at Part A's `part_complete` (estimate 1.65M). Wall time 1,884 s. One Part. No addendum to this task existed. Network: none, and nothing was fetched.

Dispatcher verdict work: `seldon_events.jsonl` in the primary holds 13 `prior_art_work*` events. None names any of the three notes, so none was skipped.

## Step 1: verify before

Each was re-run and recorded before any change. All three were still FAIL for the reasons the task lists:

| note | sha256 | problem | event |
|---|---|---|---|
| AD-032 ADDENDUM 01 | `75485a3dccbc` | `### External` carries no receipt | `e83a85ca` |
| cc5 erratum 01 | `35bfaa6db2e7` | no `## Prior art` section | `50b0f47b` |
| seldon_architectural_decisions erratum 01 | `4e14fdfc71bc` | no `## Prior art` section | `a65522f0` |

The outputs are in `docs/evidence/sel094/*_verify_before.txt`.

## Steps 2 to 4: items, searches, held support

Searches: 27 library queries and 25 internal queries, one at a time, through a script that saved each result as it completed. Every receipt and the top passages are in `docs/evidence/sel094/{ad032,cc5,sad}_receipts_{library,internal}.txt`. Every query is cited in its addendum.

AD-032 ADDENDUM 01's three external items:

| item | held support | marked |
|---|---|---|
| CAPA, ISO 9001:2015 10.2 and 21 CFR 820.100 | Neither standard is held. The cause-then-action-then-closure half is held: WHO TRS 1033 12.9 and 4.13, and NASA NPR 7150.2 ("Corrective actions are taken, recorded, and managed to closure"). The "effectiveness verified" half is not held. | the standards: from recall, not held; not relied on |
| Deming, *Out of the Crisis*, point 3 | none | from recall, not held; not relied on |
| a regression test written before the fix | NPR 7150.2 SWE-191 (regression testing) and arXiv 2502.18449 (reproduction tests built from the issue) are held. Neither states that the test must fail before the fix. That rule rests on internal FC-29 and CLAUDE.md section 5. | held in part; the rest rests on internal work |

Found and added: NIOSH's hierarchy of controls, which is held. Its point is that elimination and engineering controls come before administrative ones. WHO TRS 1033 11.5 says the same: technical controls where possible, procedural ones where they are missing. This is the closest held prior art for R1's order.

The two errata cite no external work for themselves. What they assert are facts about four cited works and one DOI. For each, held work was checked:

- cc5 item 1 (Saeedi, Peukert, Rahm 2020). The catalog record (`metadata_only`) supports the authors, year and DOI. The ESWC 2020 volume title is not in the record; it rests on SEL-037's Crossref answer.
- cc5 item 2 (KG-LLM). The held text supports the first author (Shu) and the ACML venue. The text names six authors and the catalog record seven; the record adds Yiting Zhang. The erratum follows the record. This is recorded and not resolved.
- cc5 item 5 (SplitE). The catalog record supports the erratum's row.
- cc5 item 6 (DIAL). The held PVLDB line supports the authors, venue and DOI, and gives "PVLDB, 15(1): 31-45, 2022". The erratum says 2021, following the catalog record's publication date of 2021-09-01. This is recorded and not resolved.
- Saga. The held ACM reference line carries `doi:10.1145/3514221.3526049` and the six authors. The wrong DOI's paper ("Deploying a Steered Query Optimizer in Production at Microsoft") is not held. That statement rests on SEL-037 Part D's Crossref answer. The correction itself does not depend on it.
- Both errata cite Clark, Ciccarese and Goble 2014 (held) for citation distortion as a known failure. Greenberg 2009 and Simkin and Roychowdhury 2005 are held only as reference lines and are marked from recall, not held; not relied on.

To fetch into seldon-biblio later:
1. ISO 9001:2015, clause 10.2, "Nonconformity and corrective action".
2. 21 CFR 820.100, "Corrective and preventive action".
3. W. E. Deming, *Out of the Crisis*, MIT CAES, 1986 (the fourteen points).
4. S. A. Greenberg, "How citation distortions create unfounded authority: analysis of a citation network", BMJ 339:b2680, 2009.
5. M. V. Simkin and V. P. Roychowdhury, "Stochastic modeling of citation slips", Scientometrics 62(3):367-384, 2005.
6. "Deploying a Steered Query Optimizer in Production at Microsoft", SIGMOD 2022, doi:10.1145/3514221.3526052.
7. The full texts of `adler2021incremental` (doi:10.1007/978-3-030-49461-2_23) and `xiang2025splite` (doi:10.1145/3768620), which are held as metadata only.

## Step 5: what was added

No committed file was edited. Three new addenda were added, one per family:

- `docs/design/AD-032_ADDENDUM_02_addendum_01s_prior_art_completed_from_held_work.md`. It is a sibling of ADDENDUM 01, so verify reads them together. Its Internal section cites factory F-052, DN-006 and DN-009, AD-032 FC-26 and FC-29 with their register records, and squiddy's inherited rows. All of these are outside the addenda family.
- `docs/design/evolution_burst_2026-04/cc5_sleep_function_architecture_erratum_01_misattributed_authors_ADDENDUM_01_its_prior_art_from_held_work.md`. The erratum has no AD-/DN- id, so it is matched as `<stem>_ADDENDUM_*`.
- `docs/design/seldon_architectural_decisions_erratum_01_saga_doi_ADDENDUM_01_its_prior_art_from_held_work.md`. Same matching as above.

None of them carries a ruling label or creates a register record.

## Step 6: verify after

Every receipt passes and none is a self-citation. The outputs are in `docs/evidence/sel094/*_verify.txt`:

| file | sha256 | verdict | event |
|---|---|---|---|
| AD-032 ADDENDUM 01 (with 02) | `75485a3dccbc` | PASS: 26 External, 28 Internal | `b1315d7f` |
| AD-032 ADDENDUM 02 (with 01) | `ac1e0af9bebc` | PASS | `4cfa3c84` |
| cc5 erratum 01 (with its addendum) | `35bfaa6db2e7` | PASS: 18 External, 35 Internal | `3189edfe` |
| cc5 erratum 01 ADDENDUM 01 | `1e08e4ed64bf` | PASS | `dbbf0dcd` |
| seldon_architectural_decisions erratum 01 (with its addendum) | `4e14fdfc71bc` | PASS: 10 External, 38 Internal | `886b42cd` |
| its ADDENDUM 01 | `771ccaebb83b` | PASS | `7a53b914` |

Commit order:
- Verify committed each ledger line itself (`record: prior-art verify ... (pass)`).
- An earlier `--no-record` pass committed only `state/prior_art_queries.jsonl`.
- The addenda and evidence followed in one commit, and the commit gate accepted it.

## Outside the task's Touches: main's gate was red for every branch, and this fixes it

The first Stop round refused the session. The Part gate's scoped run (`seldon gate run`) failed before any test ran:

> ImportError: Error importing plugin "seldon_gate_recorder": No module named 'seldon_gate_recorder'

The cause is on main, from the gate-recorder task `9c8c7d79` (also numbered SEL-094). `gate_plan.run` loads the recorder through a scratch directory it puts on `PYTHONPATH`. seldon.yaml's `dispatch.gate_command` and `dispatch.gate.test_command` start pytest under `env PYTHONPATH=.`, which replaces that directory. So every seldon gate, scoped or full, failed at pytest's start-up, whatever the branch held. That task's tests used scratch commands only, so they never ran seldon's own command shape.

The fix is test-first:
- `tests/test_gate_commands_load_the_recorder.py` runs each configured command's own prefix (dotenv, then env) through the real runner on a scratch repository. It requires `per_test` to be `recorded`. It was red for both commands with the ImportError above.
- seldon.yaml now sets `env PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"` in both commands. The tree's code stays first, and the runner's path follows it. The two classifier test files that quote the old form (`test_sel072_part_a`, `test_sel076_part_a`) only classify check lines, and they still pass.
- Commit: `c0e7eb46`. The new test, `test_sel094_gate_records.py`, `test_sel072_part_a.py` and `test_sel076_part_a.py` gave 224 passed.
- `seldon gate run`: changing seldon.yaml makes the plan full tier. **Full pass in 1,050 s: 4,593 passed, 8 skipped**, record `b894aa64`.

Other projects whose gate command also starts pytest under `env PYTHONPATH=<x>` have the same break. They were not checked or changed here, because this session cannot commit to other repositories.

Acceptance:
- `test -d docs/evidence/sel094` passes.
- The three `python -m seldon prior-art verify --no-record <note>` checks pass; their exit-0 dry runs were taken before recording.
- The Part A station ran the checks in this worktree and recorded `part_complete` with exit 0.

## ADDENDUM 01

This replay ran only to give the merge gate evidence that covers the tip. It changed no code, no test, no design note and no `seldon.yaml` line.

The dispatcher relaunched the task in a new worktree (`jiggly-pondering-nautilus`, branch `worktree-jiggly-pondering-nautilus`, created from main at `88280a0d`). It did not resume the kept tree `magical-sauteeing-brooks`. The session's worktree guard refuses git aimed at another worktree. So the kept branch's tip `c76cd6fa` was merged into this task branch as merge commit `1411647d`. That merge applied cleanly: main had moved 25 commits past the kept branch, and none of them conflicted. Main was not touched. This branch now holds every commit of the earlier session, including `c0e7eb46` (the gate-command fix) and the RESULT above.

Re-checked on this branch before the gate, with the branch's code first on PYTHONPATH: `test -d docs/evidence/sel094` passes, and all three `python -m seldon prior-art verify --no-record <note>` checks exit 0.

The last step is `seldon gate run --full --task 7fcf79f7`, run after this section is committed. Nothing is committed after it, so its `gate_run` record's `tree` is this commit's tree. Its outcome is in the event store, not in this file.

## ADDENDUM 02

This replay landed the branch after SEL-102 repaired main's gate command. Nothing in the work changed.

- Premise: main's `seldon.yaml` carries `env PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"` twice (lines 237 and 347, from `61b1cd64`, SEL-102). The addendum's own probe, `grep -c` with a basic regex, printed 0 under macOS grep because the pattern's `$`/`{` are not read literally. `grep -cF` with the same string printed 2. So SEL-102 has landed, and the replay went ahead.
- The kept branch `worktree-jiggly-pondering-nautilus` (tip `670d7ea1`) was merged into this session's branch `worktree-unified-doodling-lake` (from main `c3fac35c`) as merge commit `0f662007`. The merge applied cleanly with no conflicts. After it, `git diff main HEAD` touches no file under `seldon/` or `tests/` and does not touch `seldon.yaml`: `c0e7eb46`'s change and its test are identical on main. The diff holds only the design-note addenda, `docs/evidence/sel094/`, the ledger and the query log.
- Re-checked on the merged tree: `test -d docs/evidence/sel094` passes, and all three `python -m seldon prior-art verify --no-record <note>` checks exit 0. Those dry runs appended to `state/prior_art_queries.jsonl`, which is committed with this section.
- No session gate was run. Per ADDENDUM 02, the merge gate runs main's repaired command over the tip.
