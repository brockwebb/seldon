# SEL-212 hypothesis (written before the change, 2026-12-09)

With `ignore_step` extended to `.DS_Store`, a project the step has run in, whose `.gitignore` change is committed,
never lists a `.DS_Store` at any depth in `seldon.core.reconcile.dirty_entries`, so the reconciler has nothing to
refuse.

Predicted:
- In a throwaway clone of each of critical-thinking-ai, factory and aacps-ai-policy, with `.DS_Store` and
  `docs/.DS_Store` planted, `reconcile.classify` returns two `unreconciled` rows before the step and none after the
  step's change is committed.
- The step changes `.gitignore` by one comment line and one rule line and no other file.
- In a clone of a repository that already has a tracked rule (seldon's `**/.DS_Store`) the step reports `ok` and
  writes nothing.

Refuted by: any planted path still listed after the step, any other file changed, or a second line appended where a
tracked rule already ignores the file.

Red on main before the change (`python -m pytest tests/test_project_new_ignores_the_os_file.py -q -p no:cacheprovider`):
3 failed, 1 passed. The passing one is (c), "a tracked rule in any form is left byte for byte", which main already
satisfies because it writes nothing for `.DS_Store`.
