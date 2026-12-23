# AD-036 ADDENDUM 33: a receipt is judged under the segment rule its search ran under

**Date:** 2026-12-23. **Status:** Accepted. Decided in the task that builds it, SEL-282
(`cc_tasks/2026-12-23_SEL-282_a_prior_art_receipt_that_passed_on_a_named_release_passes_again.md`, filed by factory OODA-545). The
operator may override it afterwards.
**Number:** 33. SEL-284, open at writing, names 32.
**Amends:** AD-036-R2 (Amendment 33.1). No new ruling.
**Corrects:** ADDENDUM 06 section 2 item 3, which says a rebuilt index "runs the same query path as the served one". On an index
cut from the parse it did not, until this change (section 4).
**Code:** `seldon/core/prior_art.py` (`EARLIER_RULE`, `KIT_BLOCK_KINDS`, `Library.earlier_searches`,
`Library.unrecorded_default`, `release_segments`, `open_rebuilt`, `_verify_library_one`).
**Tests:** `tests/test_a_receipt_that_passed_on_a_release_passes_on_it_again.py`.
**Evidence:** `docs/evidence/receipts_on_a_named_release/` (`before.md`, `red.txt`, `green.txt`, `after.md`).

## 1. Why

R2 re-runs a receipt's query against the release it names and passes it only when the cited rows come back. That takes
the release's digest to fix the answer. It does not. On a graph cut from the parse, squiddy fills each document's places
with rows its segment rule admits, and it reads the rule when it searches. seldon-biblio takes squiddy's default. squiddy changed the
default on 2026-12-20 (`b60a3829`), and 54 of the 123 receipts on an unchanged release stopped verifying. Notes written since
hold 7 receipts that fail under the old default, so going back to it would only move the failure.

## 2. Prior art

### External

- **Reproducible builds,** which R2 already names: a second party re-derives an output from its declared inputs. *Followed:*
  the default segment rule was an input nobody declared, and this change declares it. From recall, not held; requires
  verification. The search below was read in full (48 rows) and returned nothing that states the rule.
- saved receipt: 33ac4c2eeb6b41e5

### Internal

- AD-036 ADDENDUM 06: a receipt is judged on the release it names, rebuilt when it is no longer served. *Followed,* and extended
  from the release's bytes to the rule its search ran under. It already refuses a rebuild whose `index:` block changed, for the same
  reason: a receipt is not judged under parameters it never ran with. The segment rule is outside that block.
- squiddy DN-050 R-229, the fill, and SQ-240, the change of default. *Read.* The change was right: without it a graph on the
  default got no segments from pages or markdown.
- saved receipt: 8f4eff29856a9bba

## 3. The ruling, as amended

<a id="AD-036-R2-SEL-282"></a>Amendment 33.1, of AD-036-R2: A graph receipt with a row that today's search of its release leaves out is searched again on the same release under each earlier default segment rule of squiddy's that seldon records, when squiddy's default decided the answer. It passes, as `pass (earlier segment rule)` naming the rule, only when one of those searches returned every row it cites. Otherwise it is `id_not_returned`, naming the rules tried. Every such search is logged with its rule.

## 4. What follows from it

- **A row no search returned still fails,** and so does a receipt whose rows come from two searches. The top-20 limit is unchanged.
- **An earlier rule is tried only when squiddy's default had a part:** not on a graph cut from pages, and not on one that
  names its own `block_kinds`.
- **A rebuilt release is searched with the segment rule of a served one.** `open_rebuilt` left it out, and 105 of the 123
  receipts would have failed at the next seldon-biblio release.
- **The next change of squiddy's default is named, not guessed.** A receipt that then fails says the default is one
  `KIT_BLOCK_KINDS` does not hold. Someone adds a line; the old receipts verify again.
- **What it cannot tell:** which rule a receipt ran under. The receipt does not say, so a receipt written today from the earlier
  default's rows would pass. Those rows were still returned by a search of that release.

## 5. What was not done

- **Pinning `block_kinds` in seldon-biblio's configuration.** Either value fails some notes (section 1).
- **Recording the rule in the release.** That is the lasting repair and it is squiddy's: a release's index manifest would
  carry its segment rule, and `search` would read it there. Filed to squiddy with the reproduction. Until it lands, the list here
  stands in for it.

## 6. What to watch

The count of `pass (earlier segment rule)` in a family's verdict falls only when notes are superseded. An `id_not_returned`
whose detail names `KIT_BLOCK_KINDS` means squiddy's default moved again.
