# SEL-306: slosh-pipe is adopted by the standing dispatcher, because his adopt command wrote nothing

**Status:** proposed
**Repo:** seldon (primary, where the task is tracked); slosh-pipe (seldon.yaml gains its `dispatch:` block, the launchd plist is written and loaded, its waiting register files are committed on main). L4: commit, merge, push in both.
**Date:** 2026-12-25. **Authored by:** Desktop thread for slosh-pipe, on his words of 2026-12-25 09:54 EST.
**Governing:** AD-038-R11 (`seldon dispatch adopt`), AD-034-R12 (cross-repository push), AD-034-R67 (the merge gate is asked for at adoption).
**Prior art:** internal: SEL-016 did the same for hazbrief-mcp, ICSP-012 Part 7 for icsp_notebook. Nothing is designed here.
**Failure class:** none (an adoption, not a fault) | seen before: first | cause: not known, his command left no trace in the repository; step 1 asks why | change: none to seldon's code | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.2M tokens. A reading, not a stop. Basis: SEL-016 spent 106,603 tokens on the same steps.
**Parts:** A 1.0.
**Network:** none beyond git push.
**Exclusive:** no
**Touches:** docs/evidence/adopt_slosh_pipe/

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

He asked on 2026-12-25 why slosh-pipe's work is not run by the dispatcher, ran `seldon dispatch adopt` for it, and takes it to be on. It is not: read at 14:58Z, `/Users/brock/GitHub/slosh-pipe/seldon.yaml` has no `dispatch:` block, there is no `scripts/jobs/`, and no slosh-pipe job is in `~/Library/LaunchAgents`. A Desktop thread has no shell on this machine, so it cannot finish it. He wants no step left for him.

He was told that with the dispatcher on, each pass pushes `main`, and that slosh-pipe's 43 local commits then go to its private GitHub repository.

## Part A: adopt it, and see one pass

1. Look again first. If the block, the plist or the loaded job is there by now, do only what is left. Otherwise find out from a `--dry-run` why his command could have written nothing (a prompt left open, a refusal, another directory) and say it in the RESULT.
2. In `/Users/brock/GitHub/slosh-pipe` (the primary checkout, branch `main`): commit what waits there through its hooks, or every pass fails c7. It is `docs/decisions/REGISTER.md` and `docs/decisions/register/00011` to `00013` (DN-001 D1 to D3; its CLAUDE.md rule 12). Commit nothing else.
3. Its `.env` holds five lines. By name only, never a value: does it set an API-key name that makes every pass refuse (SEL-248)? If it does, the remedy is SEL-248's. Do not print or copy a value.
4. `seldon dispatch adopt --project /Users/brock/GitHub/slosh-pipe --yes --standing-band-ref ../squiddy/squiddy/spend.yaml#job_token_cap_default --gate-command ...`. The gate command is its own suite (`pytest`, its CLAUDE.md "Environment"), run in the task's worktree with the primary checkout's `.venv`, with the worktree's `src` first on `PYTHONPATH` by its absolute path (SEL-147). `tests/test_fluid_runs.py::test_sigkill_then_resume_matches_uninterrupted` is a known timing race under load (slosh-pipe Issue 4f57beb2): leave it out of the gate by name, with that reason beside it. Time the gate once and write the time down.
5. Give the block the reasons seldon's own block has, as SEL-016 did, and the `environment:` packages the other consumers name. Commit through the hooks, load the job, set `enabled: true`, commit.
6. Read one pass from slosh-pipe's own dispatch log and quote its lines. `seldon go` for slosh-pipe must say `dispatch: on`. A refusal is written down with its reason code and its remedy is carried out if it is a setting of this adoption.
7. `docs/evidence/adopt_slosh_pipe/README.md`: what step 1 found, the gate's time, the label, the first pass.

The one task open in slosh-pipe, `44a666f9`, has no Spend or Network header, so nothing launches when the job is loaded. Its Desktop thread files the work again with those headers.

Leave no command for him to run.

Acceptance:
- `check: test -s docs/evidence/adopt_slosh_pipe/README.md` passes.
- `check: grep -q "^dispatch:" /Users/brock/GitHub/slosh-pipe/seldon.yaml` passes.
