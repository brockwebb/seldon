# SEL-194 inventory: every open task and filing in factory and squiddy, classed

Read 2026-12-08, about 20:30 to 21:30 UTC, read-only, through a `/tmp/sel194/` wrapper that runs commands with their
working directory in each repository (`run.py`, `show_all.py`, `gather.py`, `grab.py`, `archive_count.py`). Nothing
was written in either repository. Sources:

- `seldon task list` and `seldon task show <id>` for every open id, in each repository (factory 20 open, squiddy 38).
- `seldon dispatch status` in each repository: candidacy, each criterion, Touches.
- Every open task's file and its addenda, read in full.
- The later record: squiddy's `seldon task list --all`, its RESULTs and rulings (SQ-175, SQ-176, SQ-177, SQ-185,
  SQ-186R2, SQ-195, SQ-196), squiddy's `seldon_events.jsonl` for SQ-204, factory handoffs FCT-16 to FCT-19, factory
  DN-024 to DN-026, factory `scripts/library.yaml`, squiddy `squiddy/assess.py` and `squiddy/maintenance.py`.

## What a stop's lift launches (checked, not assumed)

The task's premise was that "a `proposed` task launches when the stop is lifted". The dispatcher's status says
otherwise for most of the open items:

- A **filing** (`**Kind:** filing`) is never a candidate (AD-036-R17). It closes only when an answering task files
  its return, or by `seldon task withdraw`.
- A task with **no source file** (the factory BACKLOG items and squiddy's SQ ideas) is never a candidate.
- A **blocked** task does not launch.

So lifting each stop today launches:

| Repository | Open | Candidates at lift | What launches |
|---|---|---|---|
| factory | 20 | 10 | FAC-306, FAC-308, FAC-309, FAC-323, FAC-322, FAC-324, FAC-325 at once eligible; FAC-315, FAC-316, FAC-326 behind their chains. One at a time (`max_parallel: 1`). |
| squiddy | 38 | 1 | Nothing. The one candidate, SQ-203, waits on REVIEW-012, which is held. The tree is also dirty (`seldon_events.jsonl`), which refuses every task on c7. |

Every live squiddy fix, and both fixes the task names as heads, is a **filing with no answering task**. They run only
after the coordinator files answering tasks.

## The book calls squiddy's working tree

`../squiddy/.venv` holds squiddy as an editable install pointing at `/Users/brock/GitHub/squiddy/squiddy`. The book's
admission loop runs that interpreter (`critical-thinking-ai/scripts/ctai061/admit.py` line 4). Every `squiddy admit`
subprocess loads the package from squiddy's primary main. So a merge that changes anything under `squiddy/` changes
the code of the book's next admission, mid-batch. The book's stop was lifted 2026-12-08 08:05 EST
(`.seldon/DISPATCH_STOP.lifted_2026-12-08_0805EST_operator_word_unleash_extraction`).

The rule used below: a change under `squiddy/` (the package) merges only in a gap between extraction batches. A
change only to `tests/`, `docs/`, `cc_tasks/` or `tools/` cannot change a running admission and may merge at any time.
No squiddy fix below can be shown not to change behaviour mid-run, because each one changes behaviour by design.

## The costliest fault on record: dbc8e80b (measured here)

`squiddy/assess.py` `_resolve` (line 70) joins any non-absolute `local_path` to the graph directory. It does not
expand the `archive:` form that `squiddy.held.record` writes. `document_removed` (line 149) then finds the file
"gone", and assess decides `RETIRE (document_removed)`, which retracts what the entry asserted.

In the book's `graphs/critical-thinking-evidence/corpus/manifest.yaml` (900 entries), **225 entries record
`local_path: archive:...`** with a recorded `sha256` and no `lesson_path`. All 225 take the `local_path` route in
`CATALOG_SOURCES`. **160 of them are `in_graph`**, 64 `cataloged`, 1 `assess_queue`. Each `in_graph` one is retired,
and its claims retracted, the next time assess decides on it, for example when it is admitted a second time. That is
what happened to `c92_wang_fan_retraction_note` on 2026-12-08 at 19:58:47 UTC. `maintenance.py` assesses only
`cataloged` entries (line 634), so a maintenance build does not trigger it. A re-admission or an assess run over
in-graph entries does. (Counted by `/tmp/sel194/archive_count.py`. What a retirement costs is the paid extraction of
each entry.)

## factory (20 open)

`Fix` means fix of a fault that is costing work now. Touches are the task's Touches line, or for a filing the files
its text names, marked (named).

| Id | Code | What it is, in plain words | State, date | Touches | Class, with the evidence |
|---|---|---|---|---|---|
| 75816bbe | filing | The union catalog was absent or stale when the book wrote its 122-work fetch list, so works already held went on the operator's list. | proposed, 12-08 | (named) `scripts/library.py`, `scripts/library.yaml` (`catalog.rebuild_when_stale: false`), the want-list recipe | **Fix.** The operator fetched works the machine held (Klein's study, held by hazbrief-mcp; `parasuraman2010complacency`, held by factory-kg). `library find` refused: "absent or not current". It recurs squiddy filing 600dc5d0 of 12-05 (same Klein case). No answering task. |
| 9ef34f9f | filing | The inbox router left 9 wanted works in `unmatched/` because page 1 had no title or identifier it could match. | proposed, 12-08 | (named) `critical-thinking-ai/scripts/inbox_route.py`, which factory's BACKLOG 5ff8069e moves into the Library | **Fix.** CTAI-092 matched the 9 by hand (`hand_matched.csv`). The router lives in the book, not factory. Its fix is the first step of 5ff8069e. No answering task. |
| 70cd83c3 | FAC-308 | A change whose check-in ended without judging it is offered to the next check-in. | accepted, 12-05 | `scripts/coordinator_tick.py`, `scripts/coordinator_tick.yaml`, its test, `docs/evidence/dead_check_in_changes/` | **Fix.** CTAI-078's block went unread 17 h 29 min after OODA-283 died at launch. FAC-296's record. |
| 31374e1f | FAC-325 | verify-ooda stops refusing a plan's Filed-as cell, which the check-in template says to write. | proposed, 12-06 | `scripts/coordinator_tick.py`, `templates/ooda_task.md`, its test, `docs/evidence/plan_file_spec_edit/` | **Fix.** Every check-in that follows the template fails its own check. No Filed-as cell written since OODA-218 (12-03). |
| b267fa44 | FAC-316 (+ADDENDUM 01) | Time the owner (or a quiet window) has the dispatcher stopped is not counted as the queue waiting. | proposed, 12-06; after FAC-315 | `scripts/age_watch.py`, `scripts/silent_intervals.py`, its test, `docs/evidence/stop_is_not_a_wait/` | **Fix.** Cost two check-ins (OODA-329, OODA-330). It will cost a third at this lift: factory has been stopped about two days, and the first tick after the lift reads that as queue waiting. No task order can prevent that one. |
| 3f13100a | FAC-309 | A queue that waited behind a named holder is read as ended by that holder's close. | accepted, 12-06 | `scripts/age_watch.py`, its test, `docs/evidence/queue_holder_ender/` | **Fix**, small: one check-in question (OODA-326 change 6) per occurrence. |
| 6255a490 | FAC-315 | A launch refused for a missing source file is read as ended by the commit that brought the file to main. | proposed, 12-06; after FAC-309 | `scripts/age_watch.py`, its test, `docs/evidence/source_file_ender/` | **Fix**, small: one check-in question (OODA-328 change 3). |
| 8393c1a4 | FAC-306 (+ADDENDUM 01) | factory's extract driver settles a killed kit's spend through squiddy's own settle, so a killed run is counted once. | accepted, 12-05 | `scripts/fac89_extract.py`, `scripts/fac89_extract.toml`, its test, `docs/evidence/fac89_kit_settle/` | **Backlog.** It over-counts toward factory-kg's ceiling and never under-counts. No factory-kg extraction is running. The settle recipe wrote 0 lines (OODA-325). |
| 6f3fb598 | FAC-324 | Read what factory holds on statistical process control and specify the control display's per-event table and charts. | proposed, 12-06 | `docs/evidence/control_display_spec/` (read-only) | **Backlog**, owed to the operator (FCT-16 owed 1, FCT-18 owed 2). Read-only; it would pair with a code task if factory had two lanes. |
| 37064867 | FAC-323 | Anti-pattern AP-19 gets DIAG-019's case, and its owner and fix name FAC-318. | proposed, 12-06 | `scripts/anti_patterns.yaml` | **Backlog** (the record of a failure already fixed). |
| 0e8045f6 | FAC-322 | Fold FAC-318's document line into the architecture document; stop listing a fold task whose line is already in its document. | proposed, 12-06 | `docs/architecture.md`, `scripts/se_docs_gap.py`, `scripts/se_docs_gap.toml`, its test | **Backlog** (a report's false listing). |
| b0a7c133 | FAC-326 | Apply seldon SEL-158: passing a spend estimate is recorded, not stopped; the band is the one stop. | proposed, 12-06; after FAC-325 and SEL-158 | `docs/evidence/fac326/` | **Superseded in part.** DN-024 decision 3 changed the stop again (one kill point at 10 times the estimate), and seldon SEL-170 builds it. SEL-170 is blocked (held). Applying SEL-158 now writes words SEL-170 replaces. |
| 08289796 | REVIEW-017 | Review 4,968 changed lines of factory code since 0d51a70a. | blocked, 12-06 | review output | **Backlog, held.** Its first condition (FAC-312, FAC-313, FAC-314 landed) is met; FCT-17's hold (reviews released together once their catch is measured) stands. Does not launch. |
| 43fd9c4a | filing | From seldon: the tick's bank write was read by a dispatcher pass before its commit; ten tasks were refused for one pass. | proposed, 12-05 | (named) `scripts/coordinator_tick.py` `seldon_commit` | **Backlog.** It cleared on the next pass, 6 minutes later. Asks a question; no fault costing work now. Touches the tick, as FAC-308 and FAC-325 do. |
| 2ef9a49b | filing | Quiet-window job fac321-cut-over is done; judge its evidence. | proposed, 12-06 | none (a judgment) | **Backlog.** FAC-321 is completed. Zero code; one check-in reads it. |
| e4d50fbc | filing | Quiet-window job fac321-reading (the 48-hour reading) is done; judge it against AD-040 section 8. | proposed, 12-08 | none (a judgment) | **Backlog.** Its reading is the one AD-040 section 8 compares; one check-in can close it with 2ef9a49b. |
| 59574dfc | filing | From seldon SEL-185: show recall at the point of use in factory as a function with its readings. | proposed, 12-08 | (named) `spec/factory_spec.yaml`, `scripts/flowsheet.yaml`, `scripts/flowsheet.py`, `scripts/lessons.py`, `scripts/failure_classes.py` | **Backlog.** SEL-185 is completed; this is input to c63898fe. |
| c63898fe | BACKLOG | Write the Context Manager into factory's architecture as a unit operation (Orient step). | proposed, 12-08, no file | (named) `docs/architecture.md`, flowsheet | **Backlog.** Operator's own backlog; "do not start while factory is stopped". |
| 23820c40 | BACKLOG | Document how the OODA loop works in factory, step by step, with the components each step calls. | proposed, 12-08, no file | (named) a document and one diagram | **Backlog.** Operator's own backlog. |
| 5ff8069e | BACKLOG | Finish the move to the Library and squiddy: inbox routing and acquisition leave the products. | proposed, 12-08, no file | (named) `scripts/library.py` and the router out of `critical-thinking-ai/scripts/` | **Backlog** as a whole. Its first step carries 9ef34f9f's fix. |

## squiddy (38 open)

Ex = changes code the running extraction calls (admit, assess, acquire, parse, extract, release, catalog, text
routes). Every Ex row merges only between batches (see the rule above).

| Id | Code | What it is, in plain words | State, date | Touches | Ex | Class, with the evidence |
|---|---|---|---|---|---|---|
| dbc8e80b | filing | A second `squiddy admit` retired an admitted entry because assess read its `archive:` path as a path under the graph directory. | proposed, 12-08 | (named) `squiddy/assess.py` `_resolve` | Ex (assess, admit stage 01) | **Fix, costliest.** 160 in-graph entries of the book are exposed (measured above); one retired already. |
| 2f8d6ab1 (+ADDENDUM 01) | filing | Admit's stage 03 parse fails in docling's pipeline on held copies: 3 failures on 2 entries, then a 300 s timeout whose open admission blocked the next entry. | proposed, 12-08 | (named) `squiddy/parse.py`, the stage's timeout, admission's abandoned-admission rule (R-182), routing of image-only PDFs to `full_page` | Ex (parse, admit) | **Fix.** 494 s, 394 s and about 350 s lost on the first two; 305 s and a blocked next entry on the third. Full-page OCR parsed Bodie (345.9 s). |
| 4ebd73ac | filing | `squiddy admit`'s acquire asks hosts outside the session's network allow-list, which `squiddy build` respects. | proposed, 12-06 | (named) `squiddy/acquire.py`, `squiddy/egress.py` | Ex (acquire, admit) | **Fix.** The book's loop fails such a unit after the kit admitted it; that failure is why the second admission in dbc8e80b ran. |
| 31275b98 | filing | An entry declined `excluded:held_in_library` cannot be re-opened, though the library holds no bytes and the graph now holds its own copy. | proposed, 12-05 | (named) `squiddy/assess.py`, `squiddy/records.py` | Ex (assess) | **Fix.** Bastani et al. 2025 is the core work three of the book's chapters wait on (4, 11, 18). |
| 2ee5e466 | filing | A release left at the index's wall ceiling and finished by `squiddy release` is cut again by the next build under its label and refused. | proposed, 12-05 | (named) `squiddy/release.py`, the factory node records (`NodeRecordOps.record`) | Ex (release) | **Fix.** Every release that hits the index ceiling ends `EXIT=5` with no `EXIT=0` route (CTAI-076R, CTAI-082). Same family as idea SQ-121. |
| a82ebb57 | filing | R-376's copy identity passes copies of other works whose title contains a short record title. | proposed, 12-08 | (named) `squiddy/text_routes.py` `copy_identity` | Ex (acquire) | **Backlog, prevention.** The book read every first page and held none of the three; the kit's own acquire would meet the same case. |
| b5c4a5f6 | filing | The kit has no disposition for a work its publisher retracted. | proposed, 12-08 | (named) `docs/MANIFEST_SPEC.md` section 3, the dispositions | Ex (assess, acquire) | **Backlog, needs a ruling first.** The operator's rule is held only in an entry's notes. |
| d60df014 | filing | Five held `.txt` copies once read by docling now plan the text route; their re-parse is refused, and no per-entry setting keeps the old reading. | proposed, 12-05 | (named) `squiddy/parse.py` | Ex (parse) | **Backlog.** Five entries plan `parse` on every plan and every re-parse refuses; their claims stand. |
| 2de71764 | filing | SQ-198's confirm step prints 52 x parse (unparsed), all entries the index never cuts from. | proposed, 12-06 | (named) `squiddy/parse.py` `plan` | Ex (parse plan) | **Backlog** (a report's wording). |
| 04bf662b | filing | A paper's hypotheses are extracted as findings; `ClaimKind` has no hypothesis value. | proposed, 11-30 | `squiddy/schema/base.yaml`, `squiddy/extract.py`, the prompts | Ex (extract) | **Backlog, after the extraction.** SQ-175 ruled it a fix, not yet filed: a new value moves every extraction unit key and needs pre-registration and a re-typing pass. Never while the book extracts. |
| bf5e1241 | filing | acquire writes `catalog` and `text_routes` keys no seeded `conformance.yaml` declares, so a first release over a fetched copy stops. | proposed, 12-06 | (named) `squiddy/templates/conformance.yaml` | no (a seed for new graphs) | **Moot for the book** (its own `conformance.yaml` declares both; the gate passed). Backlog for other graphs. |
| 600dc5d0 | filing | A fetch was tried for a work already held, because a browser list does not ask the union catalog. | proposed, 12-05 | none (asks rulings) | catalog | **Fix, recurred** as factory 75816bbe on 12-08. The fix that stops it is factory's (the Library's door); squiddy owes rulings on questions 2 and 3. |
| 38b28e55 | filing | The same host refused two projects six weeks apart, and the second did not know. | proposed, 12-05 | none (asks rulings) | no | **Superseded in part** by factory's `library/hosts.yaml` (FAC-293). Backlog for the rest. |
| 14350929 | filing | A closed work's claim was reachable only through a citing work's passage; the kit cannot hold that passage. | proposed, 12-05 | none (asks rulings) | no | **Backlog** (a question). |
| 706f41bd | filing | Works held outside the ten graphs are not in the union catalog; a Desktop thread cannot ask it. | proposed, 12-05 | none (asks rulings) | catalog | **Backlog**; input to the Library's design (factory DN-021, 5ff8069e). |
| d6a21e3b | filing | fss-policy-kg's manifest is the one store of held works the catalog cannot join; two routes in. | proposed, 12-05 | none (asks rulings) | catalog | **Backlog** (narrows 706f41bd item 1). |
| 2e2d4615 | filing | The operator wants one thing called library; squiddy's `library` graph and server carry that name. | proposed, 12-05 | (named) 55 files naming `graphs/library`, the extract LaunchAgent, serve | catalog, serve | **Backlog.** A rename across the catalog's globs; between batches. |
| 1fd5bf30 | filing | The release licence check reads held texts' licences, not the abstracts a graph emits. | proposed, 11-30 | none | no | **Moot**: answered by SQ-180 (merged). Closes when SQ-180's return files. |
| 5a9496cb | filing | A build cannot be held to one task's hosts without editing the operator's control file. | proposed, 11-30 | none | no | **Moot**: answered by SQ-183 (merged). Closes when SQ-183's return files. |
| 534e60fc | filing | An update notice has no place for its own title. | proposed, 12-01 | none | no | **Moot**: answered by SQ-185 (completed; return filed to the book as CTAI-071). Left open because the filing has no `Filed by:` line, so the return could not close it. |
| 2d76ab69 | filing | A two-column OCR scan parses with its columns spliced. | proposed, 12-01 | none | no | **Moot**: answered by SQ-186R2 (completed; `parse set-ocr --mode full_page`; return CTAI-077). |
| 9e9e9178 | filing | `kitpass record-pass` named as a check reruns the suite after the session ends; REVIEW-006-F1 and F2 not landed. | proposed, 12-02 | none | no | **Moot**: SQ-177 (R-352) answered the ruling; REVIEW-006-F1R2 and F2R2 landed F1 and F2; factory FAC-281 checks the line. |
| 3f38eaec | SQ-180 | The publish licence gate reaches the abstracts a public graph emits. | blocked, 12-03 | merged | no | **Done, paperwork held**: `return_unfiled (merged)`; no full-gate route under R41 (SQ-195; seldon filing e05db53f, still proposed). Does not launch. |
| 7939522d | SQ-183 | A build is held to its task's hosts without editing the control file. | blocked, 12-03 | merged | no | **Done, paperwork held**, as SQ-180. |
| 16c090de | REVIEW-012 | Review 665 changed lines of squiddy since 07df0858. | blocked, 12-05 | review output | no | **Backlog, held** by FCT-17 with the other reviews. |
| f1fb15c2 | SQ-203 | Apply factory FAC-281's return: a hand-filed task's checks only read. | proposed, 12-05; after REVIEW-012 | `docs/evidence/sq203/` | no | **Backlog.** Waits on held REVIEW-012, so it never launches while that hold stands. Its After on REVIEW-012 orders nothing it needs. |
| a75fd34a | SQ-116 idea | Explain why 33 library works hold a PDF but no text. | proposed, 11-05, no file | — | parse | **Backlog.** |
| 083864fa | SQ-117 idea | Seed a factory control file for biblio and registry. | proposed, 11-05, no file | — | no | **Backlog.** |
| 5bb91ade | SQ-118 idea | Which graphs fail conformance item 19 at their next release, and the route for each. | proposed, 11-05, no file | — | release | **Backlog.** |
| f5977b0f | SQ-121 idea | A gate-killed release leaves its marker open, refusing the next writer. | proposed, 11-06, no file | — | release | **Superseded in part** by 2ee5e466, the same marker family seen live; fold into its fix. |
| 19bbe970 | SQ-122 idea | Four tests fail in any worktree that changes `squiddy/`, because the admission subprocess imports the primary's kit. | proposed, 11-06, no file | — | no | **Backlog.** seldon fixed the same class for itself (SEL-172), not for squiddy. |
| c28a61e5 | SQ-126 idea | Key extraction currency on the PDF reader's identity, not only the text's bytes. | proposed, 11-07, no file | — | parse, extract | **Backlog**, after the extraction. |
| 063eb1f5 | SQ-127 feature | An API transport beside the CLI for other model families as raters, with operator-issued keys only. | proposed, 11-07, no file | — | extract | **Backlog** (feature). |
| 5ab0cb19 | SQ-130 idea | Two follow-ups on retirement and retraction. | proposed, 11-07, no file | — | assess, records | **Backlog.** Same files as dbc8e80b and b5c4a5f6; read with them. |
| 6625917b | SQ-135 idea | Admit Apple's Saga papers as prior art and assess what the kit adopts. | proposed, 11-10, no file | — | no | **Backlog** (research). |
| 2d6a5c7f | SQ-137 idea | One served verb that answers "held, declined or not held" before anyone recommends an acquisition. | proposed, 11-12, no file | — | catalog, serve | **Superseded in part** by factory's Library door (DN-021, `library find`) and its fix 75816bbe. |
| b421b88e | SQ-144 idea | The kit's suite stops re-running everything for every change. | proposed, 11-26, no file | — | no | **Backlog**, gated: factory DN-025 decision 8 (no other repository measured until seldon's gate work is through); FCT-16 owed item 3. |
| 8b1ce16c | SQ-145 idea | A standard-document regression set run through the real pipeline. | proposed, 11-26, no file | — | extract | **Backlog.** |

Not open, but owed and no longer queued: **SQ-204** (`8a673089`, a held-bytes revision re-parses and re-extracts) was
launched 2026-12-06 17:19Z and withdrawn by a Desktop actor 17:55Z when the lines were stopped (`exit_code 143`,
`worktree_kept`). It was a fix SQ-200 ADDENDUM 01 ruled; the book's correction of `cand_cheng_sycophancy` waits on it.
No open task carries it now.
