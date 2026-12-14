# ADDENDUM 01 to the filing from icsp_notebook (the Stop gate's no-progress rule never fires): a second trigger, from factory: the scoped gate's own row is hashed raw, so a red gate never repeats

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-14. **Author:** factory OODA-423 (the coordinator's check-in), carrying item 0 of factory DIAG-028's RESULT (task `3603175b`, kept branch `worktree-snug-wandering-deer`; its evidence `docs/evidence/diag028/stop_gate_rounds_1_to_3.txt` lands on factory's main when that branch does).

This adds a second instance to the filing. It names no fix; the choice stays seldon's.

## What factory saw

- factory DIAG-028 (read-only) was held by the Stop gate for 11 rounds, 2026-12-14T03:32Z to 04:07Z, ended only by the
  Claude Code CLI's cap on refused ends. Its only failing check was the Part gate, `seldon gate run (scoped; scoped:
  lane, reach)`, red on main's own red test (`tests/test_factory_code_selection_coverage_map.py`, fixed by factory
  FAC-445), which the session was not allowed to change.
- Its three task checks gave the same `output_sha256` in every round (`f82eb8423630`, `6cc431ca49b5`, `ea4f78ce1a57`).
- The gate's row is built `{"command", "exit", "outcome", "tail"}` with no `output_sha256` (`stations.stop_gate`, lines
  2158-2161 in release `2001114de9c1`), and `round_fingerprint` (lines 1952-1959) hashes its raw `tail`, the last 300
  characters. No `no_progress_volatile` pattern is applied to it. Round fingerprints `4b255e325bcd0ea5`,
  `e334bb550aba0ea2`, `433361d813df03f7` differ only by pytest's summary line: `in 92.45s (0:01:32)`, `in 88.60s
  (0:01:28)`, `in 134.35s (0:02:14)`.
- Masking with the current list would not be enough: the `(0:01:32)` clock form matches no pattern, and a run time one
  character longer moves the 300-character window by one character, so round 3 still differs with both masked.

## Why it is the same class, and what it adds

The icsp_notebook instance is a passing check's volatile output. This one is a failing check's: the gate row itself.
"A fingerprint over the failing checks only", one of the two answers the filing offers, would not answer this one,
because here the failing row is the volatile one. Since FAC-445's merge is the only thing that ends factory's
instance, every factory session whose gate selects that test until then is held for as many rounds as the CLI's cap
allows, about two minutes of gate each.
