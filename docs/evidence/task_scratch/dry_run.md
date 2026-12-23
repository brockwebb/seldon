# What the changed sweep would remove today, by its own dry run

Read 2026-12-23, about 10:25 EST, with `tools/dry_run.py` over the nine repositories under `~/GitHub` whose
`seldon.yaml` has a `dispatch:` block. The raw output is `dry_run.txt`. Nothing was removed: the script replaces the
functions that remove or record with ones that raise, and none was reached.

**In all, one worktree would go, and it would go today without this change.** No scratch folder would go, because no
launch has recorded one yet. No existing copy in `/private/tmp` or `$TMPDIR` is read.

| Repository | Would be removed | Stays, and why |
|---|---|---|
| aacps-ai-policy | none | none on disk |
| ai-readiness-kg | `virtual-zooming-harp` (a kept tree, task superseded; its branch, 4 commits beyond main, is kept) | `gleaming-munching-kahan`: modified files |
| arnold | none | none on disk |
| critical-thinking-ai | none | `federated-enchanting-volcano`, `enumerated-kindling-flask`: modified files |
| factory | none | `jiggly-knitting-thacker`: **no finish**, 1 commit beyond main |
| hazbrief-mcp | none | none on disk |
| icsp_notebook | none | none on disk |
| seldon | none | `2026-10-19_DISP-001_worktree_name_capped`, `streamed-whistling-seal`: modified files |
| squiddy | none | `delegated-weaving-bee`: **no finish**, 3 commits beyond main. `rosy-dancing-platypus`, `jazzy-juggling-tome`, `spicy-sparking-hinton`, `vivid-bouncing-allen`, `jaunty-sparking-blanket`: modified `kit/ledger/passes.jsonl`. `robust-purring-pelican`: modified files |

"None on disk" means that no tree of an ended task is there; a tree of a running or blocked task is not listed.

## The four trees with no finish that DIAG-035 found

| Tree | Task | Now |
|---|---|---|
| factory `bright-plotting-tiger` | FAC-189, completed | no longer on disk |
| factory `generic-bouncing-aho` | OODA-200, superseded | no longer on disk |
| factory `jiggly-knitting-thacker` | OODA-133, superseded | read by the sweep; stays, because its branch has 1 commit that main lacks |
| squiddy `delegated-weaving-bee` | SQ-206, completed | read by the sweep; stays, because its branch has 3 commits that main lacks |

Before this change neither remaining tree was read, so no pass named it. Now each pass names it with its reason. The
commit test is by ancestry, as for a redriven task's tree. DIAG-035 also found an untracked RESULT in SQ-206's tree that
differs from the one on main, which would keep it too.
