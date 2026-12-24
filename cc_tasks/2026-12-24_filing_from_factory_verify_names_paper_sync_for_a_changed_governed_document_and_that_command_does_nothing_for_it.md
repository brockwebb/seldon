# Filing from factory: `seldon verify` tells the reader to run `seldon paper sync` for a changed governed document, and that command does nothing for one

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-24
**Reporter:** factory OODA-570, passing on what arnold task 7420c207 found (factory `cc_tasks/2026-12-24_FAC-606_arnold_s_answers_to_fac_62_bf000d1e_fac_107_95f7af2a_and_the_spec_chec.md`, last paragraph)

## What was seen

In arnold, `seldon verify` prints (run again by OODA-570 on 2026-12-24):

    File hashes           2 modified: 2026-09-23_amend-workout-block-insertion.md, intensity-constructs.md — run `seldon paper sync`

- Neither file is a paper section. One is a task file and the other is `docs/ontology/intensity-constructs.md`. Both are governed documents (AD-030).
- arnold's task ran the dry run of `seldon paper sync`: no `paper/sections` directory, nothing to do.
- By its reading, what moves the hash is reading the document again in the governed graph (`make -C governed admit ID=<doc_id>`), then `seldon governed sync`.
- `seldon/commands/verify.py` adds the `seldon paper sync` advice for any drifted file. `seldon verify --fix` runs the same command.

## Cost

arnold's `seldon_verify` check has been CRITICAL since 2026-11-26, with advice that cannot clear it.

## What factory asks

The advice, and `--fix`, name the command that works for each kind of file that drifted. How is seldon's to decide.
The details are in arnold, branch `worktree-foamy-soaring-wind`, `docs/evidence/fac62_dispositions/spec_check.md`, section "`seldon_verify`".
