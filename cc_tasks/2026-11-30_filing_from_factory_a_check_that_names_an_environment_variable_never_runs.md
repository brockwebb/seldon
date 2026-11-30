# Filing from factory: a check that names an environment variable never runs, and registration accepts it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-30
**Reporter:** factory OODA-095 (the coordinator's check-in), from the lesson `check_unrunnable:bad_option` that factory's `scripts/lessons.py` counted at zero tokens (DN-006 decision 2).

## What was experienced

The stop gate found four task checks unrunnable in seldon in two days. Each was the same command form:

`python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "<task> and part_<x>"`

- 2026-11-28T08:04:25Z SEL-062 (`67146282`), `seldon_events.jsonl:14942`
- 2026-11-28T09:27:08Z SEL-063 (`481d2c09`), `seldon_events.jsonl:15070`
- 2026-11-29T20:27:20Z SEL-070 (`1b747ec7`), `seldon_events.jsonl:15531`
- 2026-11-29T21:51:53Z SEL-071 (`5e3e07ec`), `seldon_events.jsonl:15636`

Each one gave exit 2, with the tail `Error: Invalid value for '-f' "$SELDON_PRIMARY_CHECKOUT/.env" does not exist.`,
and the stop gate recorded `reason: check_unrunnable_missing_file`, `missing: ["$SELDON_PRIMARY_CHECKOUT/.env"]`.
All four tasks did merge, but only on a later launch, so each one cost a session.

The cause is in seldon: `seldon/core/stations.py` `check_argv` runs a check as `shlex.split(command)` with no shell,
so `$SELDON_PRIMARY_CHECKOUT` reaches python-dotenv as literal text. REVIEW-003's F-01, queued to SEL-072, found the
same split from the other side: merge evidence reads a check as shell, but the check runs without one. The four tasks
were filed by REVIEW-001 and REVIEW-002 from their findings. They copied the form from SEL-047 and SEL-048, where it
appears in task prose (a person's shell expands it there), into `check:` lines, where nothing expands it. The `.env`
these checks wanted is linked into every seldon worktree already (`dispatch.worktree_links`, default `.env`), so
`python -m dotenv run -- ...` without `-f` would have worked.

## What factory asks

A check whose argv still holds an unexpanded `$NAME` or `${NAME}` after `shlex.split` can never run as the author
meant. Could registration (or `seldon cc file`) refuse it, the way `parts_section_missing` is refused (SEL-065,
AD-037-R24, in `stations.py`)? The refusal should name the check and say that checks run without a shell.

The other choice is for the runner to expand a short allowlist (for example `SELDON_PRIMARY_CHECKOUT`, which
`seldon/core/worktree.py` sets) with `os.path.expandvars` before it splits the command. That widens what a check can
mean, and F-01's ruling on shell form would have to cover it. Factory prefers the refusal: it is a poka-yoke at the
point where the check is written, and it adds no new meaning to a check. Which one is seldon's ruling to make.

## What factory does meanwhile

The kind takes the disposition `filing` in `factory/scripts/lessons.yaml`, citing this file (factory FAC-115). The
tick recounts it (DN-006 decision 3), and each later event appears on factory's lessons page with what was done
about it.
