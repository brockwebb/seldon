# AD-017 ADDENDUM 01: a relative ontology source means one place

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-348
(`cc_tasks/2026-12-27_SEL-348_filing_2aa30e8a_is_answered_a_relative_ontology_path_means_the_same_place.md`), from squiddy's filing
`2aa30e8a` and SEL-105's ruling on it (`docs/evidence/sel105/rulings.md`, filing 4). The operator may override it afterwards.
**Amends:** AD-017. Two new rulings; its decision is unchanged.
**Code:** `seldon/paths.py` (`configured_ontology_dir`, `resolve_ontology_root`); `seldon/config.py`
(`get_shared_ontology_sources`, `missing_shared_ontology_dir`); the three commands that call them.
**Tests:** `tests/test_an_ontology_path_means_one_place.py`; `tests/test_paths_ontology_root.py`.
**Evidence:** `docs/evidence/ontology_source_one_place/folders.md`.

## 1. What was wrong

`shared_ontology.source` had two readers. `seldon ontology` joined a relative source to the project's folder. `seldon verify`
and `seldon paper glossary` joined it to the folder the command was started in. Neither sent a `../` source to the primary
checkout, so in a dispatcher's worktree `../seldon/ontology` named a folder that does not exist. There the first reader
used the vocabulary shipped with seldon without saying so, and the glossary check became a warning about missing rules.

## 2. Prior art

### Internal

- SEL-018, SEL-063 and SEL-071 (`seldon/core/worktree.py` `anchor`): a path in `seldon.yaml` that leaves the repository is
  counted from the primary checkout. *Followed.*
- `resolve_ontology_root` (the 2026-09-04 defect sweep, section 7.6): a source inside the repository is the running tree's own,
  so a worktree can test a vocabulary edit. *Followed.* This is where the ontology departs from the dispatch block, whose
  relative paths all go to the primary.
- saved receipt: 9b74ad32814c3384

  Its three hits are the decision registers of seldon, squiddy and factory. The rules above were found by reading the code.

### External

- RFC 8493 (BagIt) counts a listed file's path from a stated base directory, not from the reader's working directory. *Followed*
  in kind: the base is the folder that holds `seldon.yaml`. The task's Network line is `none`; nothing was fetched.
- saved receipt: 18e1ff282509611e

## 3. The rulings

**AD-017-R1.** A `shared_ontology.source` in `seldon.yaml` names one folder for every command. An absolute source is that folder. A relative one is counted from the folder that holds `seldon.yaml`, never from the folder the command was started in: if it stays inside the repository it is the running tree's own folder, and if it leaves the repository it is counted from the primary checkout.

**AD-017-R2.** When the named folder does not exist, a check reads no other vocabulary: `seldon verify` warns and `seldon paper glossary` stops, and each names the missing folder. `seldon ontology ingest` reads the vocabulary shipped with seldon, and says which folder was missing and which it read.

## 4. Why the fallback differs

- **A check answers for the rules the project named.** Read against other rules, a pass says nothing about them, and nobody
  would look. So it does not fall back.
- **Ingest fills the one shared master**, whose source is by AD-017 the vocabulary in seldon's repository. That is
  the folder the fallback reads, so a moved checkout still gives the right content. The fault was that it was silent.
- **A missing folder stays a warning in `seldon verify`**, as it was. Whether it should fail is a separate question.
- **A project that names no source** is not told anything new: nothing it named was passed over.

## 5. What follows from it

- An absolute source reads the folder it read before. In the registered repositories nothing moves.
- The footer of `seldon paper glossary` prints the source as `seldon.yaml` has it, so a relative one puts no machine path in a paper.
- A project whose `seldon.yaml` is below the top of its repository keeps its own place when counted from the primary.
