# RESULT: SEL-370, the built loop is now found from both places it was missed

**Yes, for the question that finds it in factory.** Asked from icsp_notebook or squiddy, it now lists the loop first and second, as
factory does. Before, neither listed it. For squiddy this needs the setting I filed there.
**A question worded otherwise can still miss it.** FAC-735 had asked three different wordings, not one question twice. The other two do
not find the loop with `seldon recall` in factory either. No list of repositories fixes that.
**One loss:** in factory itself, one of those wordings, used as a task's title, listed the loop fifth before. Now it is crowded out.
**The cost:** a small project's search goes from about 3 to about 20 seconds of processor time, which was 30 to 50 on the clock on a
busy machine. seldon and squiddy already took about 19.
**Nothing needs him.**
**Where to look:** `docs/evidence/recall_repositories/replay.md`.

---

## What changed

- `seldon.yaml` `recall.repositories` lists factory, seldon and squiddy. Every project that takes the block by `ref:` gets it when this
  merges: icsp_notebook, critical-thinking-ai, health-sync, hazbrief-mcp, aacps-ai-policy, red-green-button and factory.
- It is not in `decisions.repositories`, because that map also decides which projects wait on each other's passes.
- A project's own list still counts. An absent repository is a note.
- AD-031 ADDENDUM 03, with AD-031-R9.

## The replay, last 20 registered tasks each

| Project | Hits before | After | In | Out | Used hits lost | By chance |
|---|---|---|---|---|---|---|
| icsp_notebook | 113 | 147 | 35 | 1 | 1 | 1.0 |
| squiddy (with the filed setting) | 160 | 160 | 65 | 65 | 0 | 2.0 |
| critical-thinking-ai | 76 | 159 | 106 | 23 | 1 | 3.6 |
| factory (added as a control) | 144 | 160 | 47 | 31 | 0 | 4.0 |
| seldon (added as a control) | 160 | 160 | 59 | 59 | 0 | 5.8 |

- **Predicted, and held:** the loop is listed from both. **Not refuted:** the hits that go out were used less often than chance.
- **Three repositories, not twelve.** The other nine added little and pushed out more of a project's own hits.
- squiddy's own index search was off in the replay on both sides, because it cannot be put back to a past day.

## What the work found

- **The replay caught a fault in my first version.** icsp_notebook lost 8 of its own hits, some with room left in the list. Other
  repositories' task codes in its commit subjects made a file look like everyone's. Fixed, with a test that failed first.
- **A code several projects use** (`REVIEW-005`, in five) now means the project's own first. Otherwise factory's would have come first.
- **The task's premise about factory was wrong.** Its search read only itself. The eleven it lists are in its portfolio, which the search
  does not read. So factory gains too.
- **A filing gets no search at all** (AD-036-R17). The thread of 2026-12-26 would not have been shown the loop when it filed a filing,
  only when it registered a task or asked. FAC-735's own proposal, the filing tool returning what already stands, is still open.

## Not done here

- **squiddy and arnold** hold a copy of the block. Filed: squiddy `5c51681c`, arnold `f1678a0e`.
- **ai-readiness-kg** holds a copy too and is stopped. It searches only itself. Nothing was filed, as the task says.
- **hazbrief-mcp** takes the block by reference, so it needs no change.
- **slosh-pipe** has no `recall:` block, so its tasks get no search.
- **The seconds are mostly reading registers:** 1,349 YAML files in squiddy and 729 in seldon. A faster read would help every project.

## The number to watch

`Recall used:` lines naming another repository's record, 2026-12-16 to 12-30: **9 of 1,004**. By project: squiddy 5 of 120, seldon 3 of
125, arnold 1 of 101, and 0 in icsp_notebook (20), critical-thinking-ai (109) and factory (513). After: none yet, it starts at the merge.
Read it again after two weeks with `docs/evidence/recall_repositories/watch.py <from>`. If those three are still at 0, cut the list.

## Checks

- `python -m pytest tests/test_recall_searches_every_listed_repository.py -q`: 12 passed. 10 of the first 11 failed before the change
  (`red_on_base.txt`); the twelfth failed on my first version.
- `test -s docs/evidence/recall_repositories/replay.md`: passes.
- The other recall tests passed: `tests/test_recall*.py`, `tests/test_sel060_recall_*.py`, SEL-061's, SEL-178's and the context
  manager's. The whole suite was not run, as the task says.
- `seldon prior-art verify` on AD-031 with its addenda: pass.

**Files outside Touches:** `state/` (the prior-art searches' own record). In squiddy and arnold, one filing each.

Document line: AD-031 ADDENDUM 03 is new; `seldon.yaml` says what the list does.

Recall used: none

**AI use:** a Claude session wrote this. No person has reviewed it.
