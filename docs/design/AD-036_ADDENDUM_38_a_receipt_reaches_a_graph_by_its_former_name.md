# AD-036 ADDENDUM 38: a receipt reaches a graph by its former name

**Date:** 2026-12-30. **Status:** Accepted. Decided in the task that builds it, SEL-366
(`cc_tasks/2026-12-28_SEL-366_filing_0b1c84f4_is_answered_a_receipt_that_names_a_renamed_graph_by_it.md`), from squiddy's filing
`0b1c84f4`. The operator may override it afterwards.
**Adds:** AD-036-R68.
**Reads, does not amend:** AD-036-R2 (a receipt is judged on the release it names); R19 (superseded); R21, R25 and R26 (a receipt
names its graph by its directory name); R60 (records are not rewritten).
**Reads:** squiddy `docs/design/2026-12-27_DN-075_a_graph_is_renamed_without_losing_what_cites_it.md`.
**Code:** `seldon/core/prior_art.py` (`former_graphs_of`, `renamed_to`, `refuse_shared_name`, `release_commit_at`); `seldon.yaml`
(`prior_art.graphs.former_names`).
**Tests:** `tests/test_a_renamed_graph_keeps_its_receipts.py`.
**Evidence:** `docs/evidence/renamed_graph_receipts/`.

## 1. What was wrong

squiddy will rename its graph `library` to `ai-ml-literature` and leave a link at the old place. seldon names a graph by its folder
after following links, so three things would break:

1. In every other repository, a receipt that says `graph library` names no graph, and is refused.
2. In squiddy, the folder and the link are read as two graphs, and one graph is searched twice.
3. A receipt on an older release is no longer judged on that release. seldon finds the commit that recorded a release from git's
   history of the register, by the register's path today. By that path the rename commit is the first. The filing did not name this one.

## 2. Prior art

### Internal

- AD-036 ADDENDUM 29 (SEL-201) renamed the arm: writers use the new name, readers take both, no record is rewritten. *Followed*,
  now for a graph's name. The outside works on renaming a public name are cited there.
- squiddy DN-075 keeps every id and record, and leaves a link until at least 2027-03-31. *Followed.*
- saved receipt: 1590bc09f0dbf2ff

### External

- Hogan et al., arXiv 2003.02320, section 3.2.1, as DN-075 read it: a persistent address is redirected when a document moves. *Followed:*
  the declared list is the redirect, and it outlives the link.
- git's own `log --follow` continues a file's history past a rename. *Used* for item 3.
- saved receipt: 9b5a7346a4236b55

  By the lines that search printed, Hogan et al. is the only row on this subject.

## 3. The ruling

**AD-036-R68.** A renamed graph's former name shall be declared in `prior_art.graphs.former_names`, as `<repository>/<former name>: <present name>`, and a receipt or a call that names the graph by it, bare or with its repository, shall reach the graph, with or without a link at the former place. New receipts shall write the present name, and no receipt shall be rewritten. A declaration shall change nothing until the folder has moved. A graph reached by two paths shall be one graph, listed and searched once under its folder's name. A former name that also names another graph shall be refused in words and never resolved by guess. A receipt on a release from before the rename shall be judged from the commit that recorded that release, at the path the graph had then.

## 4. What follows from it

- **Why a list, and not the link.** Receipts stay for all time and the link does not. A list also says which name is the former one.
- **It reaches every repository.** Twelve hold a `prior_art:` block: seldon's own, and eleven that are a `ref` to it. One with a block of
  its own would need its own row. The row works only where the release a repository runs holds this code. hazbrief-mcp stays on its old
  release, so its 52 lines are refused there after the move; it is stopped and shelved.
- **Older releases load the key and ignore it,** so it is safe before every dispatcher has moved (`older_releases_load_the_key.txt`).
- **A row stays.** Removing it would refuse the receipts that need it. A second rename is a second row; the rows are followed in turn.
- **A configured path is followed too,** so `../squiddy/graphs/library` in this block still works when the link has gone.
- **When a new graph takes the old name,** a search that would write it is refused in that repository, as two graphs with one name
  already are (R21). A receipt that says the name with its repository, or the present name, still verifies.
- **squiddy's half of item 3 is not here.** Its `release_parity_record` asks git for the evidence folder by today's path. Until it follows the
  rename, a receipt on an older release passes as `pass (superseded)` and not on its own release. It would fail once no carried release holds
  one of its rows. No receipt that passes today is in that state.
- **Rejected: the link alone,** which would need nothing declared. The names would be lost the day the link goes.
- **Rejected: rewriting the receipts** (R60, and every verdict that names a note's bytes).

## 5. What to watch

Receipts that say `graph library` and are refused for the name: 0 before the move and 0 after. `judge.py` in the evidence folder counts them.
Before this change it was 312 of the 510 lines, all of those outside squiddy.
