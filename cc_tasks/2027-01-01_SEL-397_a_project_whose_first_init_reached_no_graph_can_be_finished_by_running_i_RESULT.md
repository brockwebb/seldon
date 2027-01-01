# RESULT: SEL-397, a project whose first init reached no graph is finished by running init again

**F-06 is fixed.** If `seldon init` could not reach Neo4j the first time, run it again once Neo4j answers: it does the database step alone and
leaves `seldon.yaml` as it is. `seldon project new` does the same.

| When `seldon.yaml` is there and its database | `seldon init` | `seldon project new`, `init` step |
|---|---|---|
| was never set up | makes the database, indexes and tasks; exit 0 | `changed` |
| was set up, or holds any artifact | refuses as before, with `--force` too; exit 1 | `ok` |
| cannot be read (no password, Neo4j down) | says why and writes nothing; exit 1 | `refused`; exit 1 |

The address, database and template come from `seldon.yaml`, not from the command line or `NEO4J_URI`.

Recall used: seldon:2026-12-30_SEL-383_the_ontology_commands_and_seldon_init_offer_no_made_up_neo4j_password_RESULT
**Failure class:** none | seen before: first | cause: as filed | change: removes the cause | sfv: unclassed
**Addenda to the task:** none. **Part A:** done. **Date:** 2026-12-31.

## What to know about the change

- **A first `seldon init` with no password still exits 0.** Its warning now also gives the folder and the command to run again.
- **A first `seldon project new` that cannot reach Neo4j now exits 1.** It used to report `changed` for the init step. Its other steps are still
  done and committed.
- **"Set up" means** the database holds the sync point, which the step now writes last, or any artifact. A step cut off before that is run again.
- **Tasks are seeded only when the event log holds no artifact,** and all in one write to the log. This also covers a deleted `seldon.yaml`, which was
  the old way out.
- **If the log holds artifacts and the graph was lost,** init makes the empty database and names `seldon rebuild`. It does not name rebuild for a
  graph that holds artifacts, because rebuild empties the graph first.

**Left as it is:** if the connection drops while the seeded tasks are being written to the graph, the log has all of them and the graph only some.
Init then says the database was set up. `seldon rebuild` repairs it, but init does not say so.

## Checks

- **Tests first:** the moved test and ten more cases failed before the change, and one more failed before the rebuild hint was corrected. The
  new file has 14 tests and all pass.
- **The tests the change touches:** `test_init.py`, the no-password file, and the test files of `seldon project new` pass.
- **Projects in use:** all 24 `seldon.yaml` files under `~/GitHub` read as set up, so a second init changes none of them
  (`docs/evidence/first_init_no_graph/`, reads only).
- **The findings record:** F-06 is `fixed` with its new test, its Issue is updated, `red_tests_queued.py` is removed, and `check` is OK.
- **The whole suite was not run.**

**The number to watch:** projects that script prints as `NEVER SET UP`. Today: none. Nobody is assigned to read it.

## Outside Touches

- `tests/test_no_tracked_file_holds_a_database_password.py` was failing before this change, on two review files that quote code. One was
  `red_tests_queued.py`, now removed. The other is REVIEW-031's `reviewer.md`, which quotes the default SEL-383 took out; I listed it as a harmless
  placeholder. The file passes.
- `docs/evidence/first_init_no_graph/`: the script above and its counts.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
