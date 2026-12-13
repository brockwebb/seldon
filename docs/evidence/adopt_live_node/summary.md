# SEL-236 Part B: live nodes adopted into seldon's and factory's stores

Every write was a line appended by `seldon artifact adopt` (this branch's code, `PYTHONPATH` = the worktree). Nothing
was written to the live graph, nothing by Cypher, no store line was removed or reordered (AD-040-R4), and
`seldon rebuild` was not run. The commands were run by `/tmp/sel236/launch.py`, which runs
`python -m dotenv -f $SELDON_PRIMARY_CHECKOUT/.env run -- python -m seldon <args>`.

| file | what | command | when (UTC) | exit |
|---|---|---|---|---|
| `red_run_before_fix.txt` | the test file against HEAD's code before Part B | `/tmp/sel236/red.py` (a shared clone of HEAD) | 2026-12-13 | 2 (no `seldon.core.adopt_node`) |
| `seldon_before.txt` | seldon replay-check before | `seldon events replay-check --project-dir . --verbose`, cwd seldon's primary | about 03:43 to 03:48 | 2 |
| `factory_before.txt` | factory replay-check before | the same, cwd factory's primary | about 03:43 to 03:48 | 2 |
| `seldon_dry_run.txt` | the 7 lines planned for seldon | `seldon artifact adopt a3defc3f-... c28689c9-... --reason <R> --project <seldon primary> --dry-run --actor cc` | about 03:48 | 0 |
| `factory_dry_run.txt` | the 20 lines planned for factory | the same for `afaa1f95-... d6289696-...`, `--project <factory primary>` | about 03:47 | 0 |
| `seldon_adopt_output.txt` | the append, then a second run | the dry-run command without `--dry-run`, run twice (the second with `--reason "second run"`) | about 03:49 | 0, 0 |
| `factory_adopt_output.txt` | the append, then a second run | the same in factory | about 03:49 | 0, 0 |
| `seldon_after.txt` | seldon replay-check after | as before | about 03:50 to 03:55 | 2 |
| `factory_after.txt` | factory replay-check after | as before | about 03:50 to 03:55 | 0 |

## Counts

| repository | items before | lines appended | items after | left |
|---|---|---|---|---|
| seldon | 9: 2 live-only DesignNotes, their 5 `INFORMS` edges, 2 replay-only ResearchTasks | 7 (2 `artifact_created`, 5 `link_created`) | 2 | the replay-only twins `b90ebeef`, `c8e02c9f` |
| factory | 20: 2 live-only ResearchTasks (FAC-100 `afaa1f95`, FAC-92R `d6289696`), 18 edges | 20 (2 `artifact_created`, 18 `link_created`) | 0 | none: "26328 events replayed; 2615 artifacts / 8493 relationships reproduced exactly" |

The second run in each repository printed `already adopted` for both ids and `appended 0 line(s)`.

factory's 18 lines include the `PRECEDES` from FAC-102 `931a3d81` and the `SUPERSEDED_BY` from FAC-92 `a2415a21`. The
store already held their `link_created` lines (6857 and 6658), but before any creation of their end node, so replay
dropped them. Each adoption writes a node's live edges in both directions after its creation. The adopted
`artifact_created` carries the live state (`completed`), so the 16 lifecycle lines each task has earlier in the store
(which replay still drops) are not needed to reproduce it.

## The 2 left in seldon

`b90ebeef-f41a-4e15-a5e6-ea4739047332` and `c8e02c9f-8e0b-4c80-b497-1ebf92e1cd91` are replay-only: store lines 11329
and 11330 create them, and no live node has their ids (SEL-228 `docs/evidence/sel228_replay_repair/not_repaired.md`,
second table). Adoption brings live state into the store, and here the store holds state the graph lacks, which is
the other direction. They need SEL-228's candidate 4, a command that withdraws named store lines with an
`events_discarded` record and a reason. That is outside this task.
