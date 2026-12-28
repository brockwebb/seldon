# arnold's 20 documents, read and not written

**Task:** SEL-357. **Read:** 2026-12-28 with `dry_reading.py` in this folder, from this task's branch.

The script runs the sync's own dry run on the real graph. Its sessions are opened for reading, so the server refuses any write. arnold's working tree and the states in its graph were the same before and after.

- **All 20 would be retired, and no other document.** arnold's ledger holds 581 documents and its graph 601.
- **Its ledger says why.** arnold's catalog job wrote a `retract` line for each of the 20 on 2026-12-25 at 08:19 UTC, with the reason "the document this entry was cataloged from is no longer on disk".
- **Predicted for its first full sync on a release with this change:** 20 retired, then "File hashes" names none. A different number refutes this reading.
- **seldon and squiddy:** none would be retired. squiddy's graph also holds 82 documents made by hand, which no ledger ever held. They have no governed id and the sync does not consider them. hazbrief-mcp has 38 such, and no governed ledger.

What `seldon verify` says for arnold with this change, before that sync:

    fail File hashes 20 missing: digital_twin.md, inventory.md, prior_art_by_layer.md, squiddy_load.md, inventory.md, amendments.md, code_paths.md, replay_schema.md, score_content_haiku.md, score_content_sonnet.md, score_content_today.md, score_haiku.md, score_sonnet.md, score_today.md, repeats.md, trace.md, candidates.md, rules.md, prior_art_from_outside.md, wanted.md — run `seldon governed sync` | fixable False

The reading:

    == arnold (seldon-arnold): 581 documents in the ledger
       graph: [('admitted', 'governed', 601)]; the same after the reading: True
       would be retired: 20
         docs/design/DN-004/evidence/evidence/digital_twin.md  file there: False
         docs/design/DN-004/evidence/evidence/inventory.md  file there: False
         docs/design/DN-004/evidence/evidence/prior_art_by_layer.md  file there: False
         docs/design/DN-004/evidence/evidence/squiddy_load.md  file there: False
         docs/design/DN-004/evidence/layers/inventory.md  file there: False
         docs/design/DN-004/evidence/logging/amendments.md  file there: False
         docs/design/DN-004/evidence/logging/code_paths.md  file there: False
         docs/design/DN-004/evidence/logging/replay_schema.md  file there: False
         docs/design/DN-004/evidence/logging/score_content_haiku.md  file there: False
         docs/design/DN-004/evidence/logging/score_content_sonnet.md  file there: False
         docs/design/DN-004/evidence/logging/score_content_today.md  file there: False
         docs/design/DN-004/evidence/logging/score_haiku.md  file there: False
         docs/design/DN-004/evidence/logging/score_sonnet.md  file there: False
         docs/design/DN-004/evidence/logging/score_today.md  file there: False
         docs/design/DN-004/evidence/plans/repeats.md  file there: False
         docs/design/DN-004/evidence/plans/trace.md  file there: False
         docs/design/DN-004/evidence/rules/candidates.md  file there: False
         docs/design/DN-004/evidence/rules/rules.md  file there: False
         docs/design/DN-004/prior_art_from_outside.md  file there: False
         docs/design/DN-004/wanted.md  file there: False
       dropped, file still there, kept: []
       would be restored: []
    == seldon (seldon-seldon-self): 179 documents in the ledger
       graph: [('admitted', 'governed', 179)]; the same after the reading: True
       would be retired: 0
       dropped, file still there, kept: []
       would be restored: []
    == squiddy (seldon-squiddy): 561 documents in the ledger
       graph: [('admitted', 'governed', 203), ('cataloged', 'made by hand', 82)]; the same after the reading: True
       would be retired: 0
       dropped, file still there, kept: []
       would be restored: []
