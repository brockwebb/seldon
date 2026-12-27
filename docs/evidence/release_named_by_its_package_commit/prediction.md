# SEL-333: the prediction, written before the replay was run

1. The release named at a merge (`newest_package_commit` of `merge.commit`) holds that merge: all of them (111 of 111 when
   the task was written; the store has grown since).
2. The release one package commit older is refused: all of them.
3. The release that was really promoted next after SEL-319, SEL-320 and SEL-325 (`3b5d83f6`, `5a0ae36b`, `22c3e6e3`) holds each.
4. Over each merge and the ten releases built before and after it, the changed function agrees with the task's own wording
   ("no commit that the needed one reaches and the release does not touches a package path"), read by a separate git walk
   with `--full-history`: no disagreement.

Refuted by any release that is read as holding a merge whose package commits it lacks, or by one built from a merge and refused.
