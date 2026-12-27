# AD-037 ADDENDUM 21: a release holds a change when it holds the package as it stood there

**Date:** 2026-12-27. **Status:** Accepted. Written by SEL-333
(`cc_tasks/2026-12-27_SEL-333_a_release_that_holds_a_changes_code_is_read_as_holding_it.md`), from factory DIAG-046.
**Amends:** AD-037-R37 (Amendment 21.1): what "contains" means. No new ruling.
**Reads, does not amend:** AD-037-R26 (a pass never changes release), R33 and R34 (a pinned repository's own link).
**Code:** `seldon/release.py` (`lacking`, `holds`, `current_holding`); `seldon/commands/dispatch.py` (`release_holds_change`,
the hold's message).
**Tests:** `tests/test_a_task_runs_on_a_release_that_holds_its_change.py`.
**Evidence:** `docs/evidence/release_named_by_its_package_commit/replay.md`.

## 1. What was wrong

ADDENDUM 17 says "Containment is commit ancestry in seldon's checkout". That is right for two commits named by the same rule.
These two are not. A release is named by the newest commit that touches the package (`newest_package_commit`). A task id in the
header resolves to the commit its merge recorded, the tip of the merged branch, which is usually the task's RESULT and touches
no package path. So the release built from a merge was read as lacking that merge, and the waiting task was held until some
later, unrelated change to the package had been released. All three tasks that have carried the header were held this way on
2026-12-26 (squiddy SQ-285 and SQ-288, factory FAC-678).

## 2. Prior art

### Internal

- `newest_package_commit`, the rule that names every release. *Followed:* it now names the needed commit too, and there is no
  second list of paths.
- AD-037 ADDENDUM 17, section 3: `git merge-base --is-ancestor` as the standard test of "contains this change". *Kept:* it is
  asked of two commits named by one rule.
- saved receipt: 4c4431ca0efdd8bc

### External

The task's Network line is `none`; nothing was fetched.

- saved receipt: 9b5ce433c72e2675

  The rows read share words with the query (version, commit, build). None is about whether a build contains a change.

## 3. The ruling, as amended

<a id="AD-037-R37-SEL-333"></a>Amendment 21.1, of AD-037-R37: A release contains a needed commit when it contains the package as it stood at that commit: the newest commit reachable from the needed one that touches a package path (`PACKAGE_PATHS`), found by the rule that names a release, is the release's commit or an ancestor of it. Two cases keep plain ancestry of the needed commit itself: a live checkout read at its HEAD, and a needed commit with no package commit behind it. The hold's message names the header's ref, the commit it resolved to, and the package commit the release lacks when that is another one.

## 4. What follows from it

- **A task that names a seldon task id launches on the release built from that task's merge**, and on every later one.
- **A needed commit that touches no package path** asks for the package as it stood there. A release does not carry seldon's
  documents, so there is nothing else in it to ask about.
- **Not chosen:** `git rev-list <release>..<needed> -- <paths>` being empty, the form the diagnosis replayed. The two agree on
  seldon's record. They differ when the needed commit is a merge that brought the package in unchanged and the release is
  later than the parent it came from: the range form then lists the merge itself, and the release would be refused for a commit
  that changed nothing in the package (tested).
- **How a release is named, built or promoted, which link a repository has, and when a hold rings** are untouched.

## 5. What to watch

For each later task that carries `Needs seldon: <task id>`: the time from the promotion of the release built from that task's
merge to the first full pass of an unpinned consumer that reports c20 ok. It was 23, 45 and 54 minutes or more on 2026-12-26.
Expected: one pass interval. It is read from seldon's `release_promoted` events and the consumer's `dispatch_launched` payload
(`criteria.c20`).
