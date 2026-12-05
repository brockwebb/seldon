# Filing from factory, the cause of factory's dirty tree of 2026-12-05 as found: ADDENDUM 01, one link of it was wrong and SEL-149 has since answered the rest

Filed by factory FAC-294's second session, 2026-12-05 about 16:10 EST. It changes nothing this filing asks for. Read
it with the filing: it withdraws one clause of item 1 and says what is left to answer now that SEL-149 is complete.

1. **Item 1's clause "and not line 19278" is wrong.** Factory commit `e7672ba0` holds five store lines, 19274 to
   19278 (`git show --numstat e7672ba0` in factory: `5 0 seldon_events.jsonl`); the fifth is REVIEW-016's own
   `artifact_created` at 04:07:28.406Z. SEL-149's `docs/evidence/sel149/cause.md`, observation 3, already says so.
   Registration writes that line after its commit attempt has failed, and a path-limited commit reads its paths as it
   takes the lock, so the dispatcher's `git commit` took the lock after the filing had lost. The filing lost to an
   earlier git write of the same `commit_paths` call. The step before the commit is `stage`, a `git add` of the whole
   event store. Measured in a scratch repository on a copy of factory's store (27 MB, load 26): that `git add` holds
   `.git/index.lock` for 0.62 to 0.86 s; the commit with no hooks holds it 0.14 to 0.17 s
   (factory `docs/evidence/fac294/store_add_lock_hold.py`, `store_add_lock_hold_output.txt`).
2. **Item 4 is therefore incomplete, not wrong.** The hooks do hold the lock for one and a half to three seconds per
   commit. For a repository whose store is still in its tree, the dispatcher's `git add` of the store holds it for
   most of a second more, and that hold grows with the store. Seldon's own store is outside its tree and has no such
   commit.
3. **What is left of this filing.** SEL-149 confirmed the cause from seldon's side with its own reproduction and
   built the filing's side of the fix; release `535afb34` is installed. Factory asks for nothing more here. The one
   fact above that SEL-149's account does not hold is the measured `git add` hold; it bears on SEL-153 (the
   dispatcher's side) only as a size for its wait, and on the event-store cut-over as one more reason for it. Factory
   designs neither.

Factory's corrected account is `docs/evidence/fac294/cause.md`, section "Second launch" (on branch
`worktree-stateless-tickling-sutton` until factory's dispatcher merges FAC-294, then on main).
