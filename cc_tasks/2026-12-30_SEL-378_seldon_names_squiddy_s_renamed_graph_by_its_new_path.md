# SEL-378: seldon names squiddy's renamed graph by its new path

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-30. **Authored by:** cc:SEL-366, step 6 of that task.
**Governing:** AD-036-R68 (a renamed graph is reached by its former name); AD-037-R3 (the calibration set); squiddy `docs/design/2026-12-27_DN-075_a_graph_is_renamed_without_losing_what_cites_it.md`, section 4, step 5.
**Prior art:** internal: SEL-366 and AD-036 ADDENDUM 38; SEL-202R, which switched a key of the same block after its rename was released. External: none, a change of paths.
**Failure class:** none (a planned follow-up)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 150k tokens. A reading, not a stop. Basis: judgment: three files, one of them written by a script.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** seldon.yaml, models/calibration/set.yaml, scripts/qc001/seed_calibration_set.py
**Premises:**
- premise: squiddy has renamed the graph and left the link ../squiddy/graphs/library at its old place | check: test -L /Users/brock/GitHub/squiddy/graphs/library | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

squiddy's graph `graphs/library` becomes `graphs/ai-ml-literature`, and a link stays at the old place until at least 2027-03-31. Three files here still say the old path. They work through the link, and would be the last readers of it in seldon.

## Part A

1. `seldon.yaml`, `prior_art.graphs.graph`: `../squiddy/graphs/library` becomes `../squiddy/graphs/ai-ml-literature`. Correct the comments beside it that call the graph `library`. Keep the `former_names` row: old receipts need it for all time.
2. `scripts/qc001/seed_calibration_set.py`: the constant and the sentence that name the path.
3. `models/calibration/set.yaml`: ten `manifest:` rows. The file says not to edit it by hand, so run the script. First run it unchanged and compare: if it no longer writes the committed file, because the manifest has changed since, change only the ten paths and say so in the RESULT.
4. Find who holds the hash of `set.yaml` before changing it (calibration reports, `models/registry.yaml`, tests), and say in the RESULT what the new hash changes for them. Rewrite no past report.

Acceptance:
- `check: python -m pytest tests/test_a_renamed_graph_keeps_its_receipts.py tests/test_prior_art.py -q -p no:cacheprovider` passes.
- `check: sh -c "! grep -q squiddy/graphs/library seldon.yaml models/calibration/set.yaml scripts/qc001/seed_calibration_set.py"` passes.

## What not to do

- Change no receipt, no past record and nothing in squiddy.
- Do not remove the link.

**AI use:** a Claude session wrote this task. No person has reviewed it.
