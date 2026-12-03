# SEL-120: the session guard reads HOME+=, printf -v HOME and read HOME as moving the line's HOME

**Status:** proposed
**Author:** REVIEW-010 (a dispatched session that did not write the reviewed code), 2026-12-03, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e
**Found in:** seldon:docs/reviews/2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e/review.md#F-04
**Governing:** AD-036 (the session guard and its planted controls, `limits_tried`), SEL-101 (REVIEW-008 F-02: a bare `cd` reads the HOME the line has set), PL-018 (the OS-enforced deny that is the root-cause fix; out of scope here).
**Prior art:** Saltzer and Schroeder 1975 (fail-safe defaults: an unrecognised write to HOME makes the directory unknown, not the old one); the bash manual ("Bash Variables": `HOME`; "Shell Parameters": `+=` appends; "Bash Builtins": `printf -v var`, `read`, `mapfile`/`readarray`, `getopts` assign a named variable); DeMillo, Lipton and Sayward 1978 (planted controls, the guard's `PLANTED_SPELLINGS` harness).
**Spend:** est. 250k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/
**Parts:** A 1.

REVIEW-010 F-04 (major, CONFIRMED by probe on 2026-12-03): `simple_commands("<line>", Path("/w"))` reads the later `cat` against the hook's home only, so the guard checks `~/<sibling>` while the shell reads `<new HOME>/<sibling>`:

- `HOME+=/GitHub; cd && cat x/y` -> `['/Users/brock']`
- `printf -v HOME /tmp/p; cd && cat x/y` -> `['/Users/brock']`
- `read HOME <<< /tmp/p; cd && cat x/y` -> `['/Users/brock']`

(`HOME=/tmp/p; cd && cat x/y` gives both directories, as SEL-101 made it.) `_line_home_change` (`seldon/core/controls.py:421`) recognises `NAME=value` and the `_SETTING_BUILTINS` only; `HOME+=` fails `isidentifier()` on `HOME+`, and the assigning builtins are not read. None of these is in `PLANTED_SPELLINGS` or `KNOWN_GAP_SPELLINGS`, so `limits_tried` reports ok over the gap.

## Part A: an unrecognised write to HOME makes the line's HOME unknown, test-first

1. Write the red tests first (`tests/test_sel120_home_writers.py`) and run them red on this code: for each of the three lines above, and for `mapfile HOME`, `readarray HOME`, `getopts o HOME` and `HOME+=x` after `builtin`/`command`/`export`, a guarded path reached after a bare `cd` is refused by the hook (as SEL-101's tests for `HOME=dir;` do).
2. Fix `_line_home_change` so `HOME+=value` (standalone or as a setting-builtin operand) and any assigning builtin naming `HOME` (`printf -v HOME`, `read [opts] HOME`, `mapfile`/`readarray HOME`, `getopts <spec> HOME`) move the line's HOME to unknown, so later commands are read against every directory the line has been in (fail-safe: the reading the `unknown` move already gives a `popd`). Run green.
3. Add the three REVIEW-010 lines as planted controls in `PLANTED_SPELLINGS` (each with its probe in the planted table), so `limits_tried` proves them each run.

**This task may not:** start the OS-level mediation (PL-018), change the known-gap list's existing entries, or touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel120 or sel101 or guard"` passes.
