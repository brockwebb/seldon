# SEL-382 ADDENDUM 01: read each project's count beside the selection it uses

**Date:** 2026-12-31. **Authored by:** seldon SEL-395, a dispatched session, from arnold ARN-047's answer to the filing SEL-370 sent. It changes no check, no header and no Part.

## 1. What arnold's answer adds

Whether a session names another repository's record depends on two settings: which repositories are read (`recall.repositories`), and how hits are chosen (`recall.selection.mode`). SEL-382 judges the first. The second can also hold a project at 0.

Arnold replayed 29 of its own tasks, which said they used 43 records. `touch` hands over 15 of the 43 and `lexical` 35. SEL-395 ran the replay again and got the same counts. `touch` never hands over a RESULT only because it shares words with the task (`lexical_min_shared_terms.result: null`), so a project whose tasks cite little is shown few.

The measure favours `lexical`: a session could mostly name only what it had been handed, and arnold had handed by `lexical`. It does not show that `touch` is worse in general.

## 2. What to do with it

1. Beside each project's count, give its selection mode in the window. On 2026-12-31 arnold and squiddy are on `lexical`; icsp_notebook, critical-thinking-ai, factory and seldon are on `touch`. Read it again then.
2. Before concluding "cut the list" from a 0 in icsp_notebook, critical-thinking-ai or factory, look at the `recall_listed` records: was another repository's record handed over at all? If it was handed and not used, that counts against the list. If it was hardly handed, the selection is the likelier reason; say so instead.
3. Arnold's window starts when ARN-047 merged, 2026-12-31. It took the block by reference with `selection: {mode: lexical}`.

Where to look: arnold `docs/evidence/arn047/README.md` and its RESULT, `## For seldon`.

**AI use:** a Claude session wrote this addendum. No person has reviewed it.
