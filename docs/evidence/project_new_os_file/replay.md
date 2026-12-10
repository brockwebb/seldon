# SEL-212 replay: the ignore step in throwaway clones

Run 2026-12-10T02:24:30Z by `docs/evidence/project_new_os_file/tools/replay.py` from seldon's SEL-212 worktree. Each repository's primary checkout was `git clone`d into a temporary directory (deleted after); `.DS_Store` and `docs/.DS_Store` were planted; `reconcile.classify` was read with the clone's own `seldon.yaml`; `project_new.ignore_step` was run; its `.gitignore` change was committed in the clone; `classify` was read again. No original was written. The hypothesis, written before the change, is `hypothesis.md`.

| Repository (clone of HEAD) | Predicted step | Actual step | Unreconciled before | Unreconciled after (committed) | Files the step changed | Lines appended | Holds |
|---|---|---|---|---|---|---|---|
| critical-thinking-ai (ea4f84d4) | changed | changed: .gitignore + .DS_Store | .DS_Store, docs/.DS_Store | none | .gitignore | `# macOS Finder's per-folder file; never a record (SEL-212).`<br>`.DS_Store` | yes |
| factory (8bd353e4) | changed | changed: .gitignore + .DS_Store | .DS_Store, docs/.DS_Store | none | .gitignore | `# macOS Finder's per-folder file; never a record (SEL-212).`<br>`.DS_Store` | yes |
| aacps-ai-policy (46c0e9a) | changed | changed: .gitignore + .DS_Store | .DS_Store, docs/.DS_Store | none | .gitignore | `# macOS Finder's per-folder file; never a record (SEL-212).`<br>`.DS_Store` | yes |
| seldon (6596363d) | ok | ok: .seldon/, .DS_Store ignored | none | none | none | none | yes |

Predicted for the three without a tracked rule: two unreconciled rows before, none after; one comment line and one `.DS_Store` line appended; no other file changed. Predicted for seldon (tracked `**/.DS_Store`): `ok`, nothing written, nothing unreconciled.

What ignores each planted file after the step (`git check-ignore -v --no-index`):

- critical-thinking-ai `.DS_Store`: `.gitignore:18:.DS_Store	.DS_Store`
- critical-thinking-ai `docs/.DS_Store`: `.gitignore:18:.DS_Store	docs/.DS_Store`
- factory `.DS_Store`: `.gitignore:107:.DS_Store	.DS_Store`
- factory `docs/.DS_Store`: `.gitignore:107:.DS_Store	docs/.DS_Store`
- aacps-ai-policy `.DS_Store`: `.gitignore:38:.DS_Store	.DS_Store`
- aacps-ai-policy `docs/.DS_Store`: `.gitignore:38:.DS_Store	docs/.DS_Store`
- seldon `.DS_Store`: `.gitignore:50:**/.DS_Store	.DS_Store`
- seldon `docs/.DS_Store`: `.gitignore:50:**/.DS_Store	docs/.DS_Store`

**Hypothesis holds** in 4 of 4 clones.
