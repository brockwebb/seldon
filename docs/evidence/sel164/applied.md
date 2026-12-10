# SEL-164: what factory's FAC-321 return asked of seldon, and what was found applied

Read 2026-12-09 from the live record. Every reading below names its source. The scripts are `tools/` beside this
file, run from any directory with seldon's `.env` reachable through `$SELDON_PRIMARY_CHECKOUT`.

## 1. The filing is closed in factory's graph, by this return

`tools/filing_state.py seldon-factory 000205ed e5e311c8` (graph `seldon-factory`):

| artifact | state | carried |
|---|---|---|
| `000205ed` filing from seldon, the event store cut-over in every repository after SEL-096 | `completed` | `closed_by_return: seldon:cc_tasks/2026-12-06_SEL-164_…_seldon_b.md`, `closed_by_task: factory:e5e311c8-…` |
| `e5e311c8` FAC-321 | `completed` | `answers_external: factory:000205ed-…` |

The return's one request ("close the filing for factory") was carried out by `seldon cc return` when it filed this
task (AD-036-R17, SEL-082). There was nothing left to close.

## 2. Factory's cut-over ran, and its outcome is factory's to judge

`factory/state/quiet_window.jsonl` rows 19 to 46 and `factory/docs/evidence/fac315/cut_over_output.txt`:

- `fac321-cut-over` drained from 17:57:12Z and ran 2026-12-06T18:12:06Z to 18:13:14Z, outcome `done`.
- `store_before`: 22,355 lines, 28,830,763 bytes, last event `042fe579`.
- `cut_over`: main commit `6642cd95` ("chore: the event store cuts over to git's common directory"). `refs/seldon/events`
  is at `8ae0f406` with 22,355 lines and 28,830,763 bytes. The branch and the ref were both pushed.
- `store_after`: `.git/seldon/events.jsonl` has 22,355 lines and the same last event at line 22,355 ("count equal").
  The tracked file is gone.
- `factory_reads` (`plan_page.py --check-store`): the store is read at the common directory, 22,355 lines.
- `verify` exited 2, but its Event log line is `✓ Event log 22355 events readable`. The one ✗ is `Commit hook:
  hook_bypassed` for factory's DN-021 prior-art verdict (commit `7155b717`), and the three ⚠ are requirements,
  prior-art drafts and a gate-slice warning. None of them names the store. The job's pass condition is the Event log
  line and `store_after`, so `done` is correct.
- 2026-12-09, `tools/placement.py`: factory `placement='common_dir'`, `seldon_events.jsonl` untracked, and
  `refs/seldon/events` at `fe8adbc5`. The ref has moved on from the cut-over's seal, so passes are sealing to it.

`fac321-reading` (2026-12-08T18:15Z, `after_48h.txt`):

| window | commits on main | record or register | dirty-tree notices |
|---|---|---|---|
| 48 h before | 1,015 | 781 (77%) | 8 |
| 48 h after | 33 | 18 (55%) | 0 |

That zero is not yet evidence. Factory was stopped until 2026-12-08T23:00Z, so its dispatcher evaluated almost
nothing in that window (seldon DIAG-004). Factory's FAC-341 (`76109584`, proposed, premise 2026-12-10T23:00Z or later)
re-reads the same count over the first 48 hours of passes that evaluated. The judgment is factory's, as the return
says. Seldon has nothing to add to it.

## 3. The six other consumers: the closed filing's remaining scope is still held

The filing went to factory because factory keeps the portfolio's list of repositories. It asked for the cut-over in
seven repositories, and it asked factory for an order and for one task per repository or one pass. FAC-321 did the
cut-over for factory only. Closing the filing would drop the other six unless something else holds them.

Live placement, `tools/placement.py`, 2026-12-09:

| repository | `event_store.placement` | `seldon_events.jsonl` tracked | `refs/seldon/events` |
|---|---|---|---|
| seldon | `common_dir` | no | `bb404cbc` |
| factory | `common_dir` | no | `fe8adbc5` |
| hazbrief-mcp, squiddy, critical-thinking-ai, aacps-ai-policy, ai-readiness-kg, icsp_notebook | unset (`working_tree`) | yes | none |

Something else does hold them: factory's plan
`factory/cc_tasks/plans/2026-12-03_seldons_event_store_cut_over_is_read_after_its_week_and_then_reaches_every_repository.md`.

- W1 is seldon's seven-day reading (SEL-103 Part C), after 2026-12-10T04:54Z.
- W2 is "the cut-over reaches every other registered repository, one per repository", and waits on W1 reading no
  store finding.

That table answers the filing's two questions: the order is after seldon's week, and it is one task per repository.
FAC-320 (`docs/evidence/fac320/coverage.md` line 53) records W2 as the carrier. So no new filing is made here, because
one would duplicate W2.

## 4. FAC-321's lesson for the other consumers, and where it reaches them

The lesson: run the whole suite on a cut-over clone first, because a reader of the tracked path turns main red. In
factory, 10 tests in 4 files read `seldon_events.jsonl` by path. This finding is recorded in FAC-321's RESULT and
`factory/docs/evidence/fac315/observed.md`, in this task's file, and here. Each consumer's W2 task is authored in
factory, and registration recall searches factory's history, where FAC-321 is the nearest result on "event store cut
over". Seldon's command is unchanged. The return asks nothing of seldon's code, and the cut-over cannot know a
consumer's readers.

## 5. What came back to seldon after the cut-over

No filing from factory dated 2026-12-06 to 2026-12-09 names a cut-over refusal. Two name consequences of the store's
new life, and each is filed in its own right:

- `cc_tasks/2026-12-09_filing_from_factory_factorys_pass_is_refused_whole_for_seldons_pass_because_the_two_dispatchers_fire_in_phase.md`
  ("factory's fire seals and pushes its event store before it reads seldon's lease");
- `cc_tasks/2026-12-09_filing_from_factory_a_serial_projects_dead_supervisor_is_never_reaped_…_dirty_tree.md`, which
  concerns squiddy's still-tracked store. That is the class W2's cut-over removes.
