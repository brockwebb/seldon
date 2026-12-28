# RESULT: SEL-348, a relative ontology path means the same place to every command

**Date:** 2026-12-27. **Outcome:** done, Part A. **Answers:** seldon:2aa30e8a

A relative `shared_ontology.source` is now counted from the folder that holds `seldon.yaml`: inside the repository it is the
running tree's own folder, and outside it (`../seldon/ontology`) it is counted from the primary checkout, for `seldon ontology`,
`seldon verify` and `seldon paper glossary` alike. No repository reads a different folder than before.

**One finding to act on:** red-green-button names a vocabulary folder that no longer exists, so its glossary check reads nothing.
See below.

Recall used: seldon:2026-12-02_SEL-105_seldon_rules_on_seven_waiting_filings_each_gets_its_fix_task_or_a_recorded_decline_RESULT, seldon:AD-017, seldon:2026-10-30_SEL-018_relative_dispatch_paths_resolve_against_the_primary_checkout_RESULT, seldon:LESSON-003

**Failure class:** none (no class holds seldon/config.py) | seen before: first | cause: `get_shared_ontology_source` and `get_shared_ontology_sources` return `Path(source) / vocabulary` with no project directory, so a relative source is read against the directory the command was started in, while `resolve_ontology_root` joins it to the project (record: seldon/config.py `get_shared_ontology_sources`; seldon/paths.py `resolve_ontology_root`) | change: removes the cause | sfv: unclassed

## What changed

- **One function**, `configured_ontology_dir` in `seldon/paths.py`, says which folder the source names. All three commands call it.
- **A missing folder.** The two checks read no other vocabulary: `verify` warns and `paper glossary` stops, and each names the
  folder. `ontology ingest` still reads the vocabulary shipped with seldon, and now says so. The reasons are in the addendum, section 4.
- **The glossary's footer** prints the source as `seldon.yaml` has it, so a relative one puts no machine path in a paper.
- The rulings are AD-017-R1 and R2, in `docs/design/AD-017_ADDENDUM_01_a_relative_ontology_source_means_one_place.md`.

## The folders read, before and after

A sibling source on a scratch repository, `../sibling/ontology`:

| started in | command | before | after |
|---|---|---|---|
| primary checkout | all three | the sibling | the sibling |
| its worktree | `ontology` | the shipped vocabulary, silently | the sibling |
| its worktree | `verify`, `paper` | a folder that does not exist | the sibling |

The real configurations, read only:

| repository | source | before | after |
|---|---|---|---|
| aacps-ai-policy, ai-readiness-kg, critical-thinking-ai, factory, hazbrief-mcp, slosh-pipe, squiddy | `/Users/brock/GitHub/seldon/ontology` | that folder | the same |
| icsp_notebook | `/Users/brock/Documents/GitHub/seldon/ontology/` | that folder | the same |
| seldon | `ontology/` | its own tree; the checks only when started there | its own tree, always |
| red-green-button, `ontology` | a release folder, gone | the shipped vocabulary, silently | the same, and says so |
| red-green-button, `verify` and `paper` | the same | nothing | nothing, and names the folder |
| arnold | none | no shared check | no shared check |

Eight more projects that are not in factory's registry table were read too, and none moves. Every row is in
`docs/evidence/ontology_source_one_place/folders.md`, with the script that made it.

## red-green-button

Its `seldon.yaml` names `~/.seldon/releases/0c288196…/ontology`, and that release has been removed. `seldon init` writes the folder
beside the seldon that runs it, so a project made by a dispatched session gets a release's folder. I changed neither, because the
task keeps to one repository and `init` is outside it. The cause is filed as a seldon Issue. The repository needs
`source: ../seldon/ontology` once this lands. factory and critical-thinking-ai can make the same change, but nothing is wrong there today.

## Tests

- `tests/test_an_ontology_path_means_one_place.py` was written first: 10 of its 11 tests failed. Most of those failed because the old
  functions take no project folder, so the disagreement itself is shown by the before table above.
- The acceptance files pass (65 tests). So do 358 more, for paper, init, verify, ontology sync, docs and the decision register.
  `seldon prior-art verify` passes on the addendum. The whole suite was not run; the merge gate selects for this change.

**Files outside Touches:** `docs/evidence/ontology_source_one_place/`, and the prior-art logs the search command writes.

## For squiddy

**Title:** seldon.yaml names the shared vocabulary by a relative path
**Edit needed:** one line of `seldon.yaml`, `shared_ontology.source`
**Needs seldon:** SEL-348
**Touches:** seldon.yaml
**Spend:** est. 0.1M tokens. Basis: one line, one command and a RESULT.

1. In `seldon.yaml`, under `shared_ontology:`, replace the `source` line with:

   ```yaml
     source: ../seldon/ontology
   ```

2. **The release that must run first:** the first seldon release made after SEL-348 merged. An older one finds no such folder from a
   worktree. The `Needs seldon` line holds this task until squiddy's dispatcher runs a release that has it.
3. **See that it worked:** from the session's worktree, run `seldon verify` and read its Glossary line. It should say
   `No violations (validity)`. A line saying the source "does not exist" means the folder was not found.
