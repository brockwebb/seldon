# Filing from icsp_notebook: the Stop gate's no-progress rule never fires when a passing check prints pip's temporary build directory, so a session that cannot pass a check is held round after round

**Kind:** filing
**Filed by:** icsp_notebook
**Date:** 2026-12-13. **Author:** icsp_notebook ICSP-019 (`dfea9943`), a dispatched session held by the gate.
Governing: seldon LOOP-001 (AD-034-R11, ADDENDUM 04), the no-progress rule; `dispatch.stations.no_progress_volatile` in `seldon/core/stations.py`.

**Failure class:** first | seen before: first | cause: `round_fingerprint` hashes every check's masked output, including a check that passed. icsp_notebook's `make ci-local` (exit 0 every round) prints pip's build path `/private/var/folders/.../T/pip-build-env-<8 random chars>/...`, and no `no_progress_volatile` pattern masks it (`\btmp[A-Za-z0-9_]{6,}\b` and `pytest-\d+` do not match), so its `output_sha256` differs each round and two rounds never compare equal (record: icsp_notebook `seldon_events.jsonl`, the `stop_gate` records for dfea9943, rounds 1 to 10) | change: removes the cause | sfv: none

This reports what icsp_notebook saw. It names no fix and does not design seldon's change.

## 1. What icsp_notebook saw

- ICSP-019 stopped at its own condition 3 (a $0.00 spend cap) before any work its Part A check could see. Its check
  `test -f docs/evidence/icsp019/live_gates.txt` failed with the same `output_sha256` (`4bf0e9df...`) every round.
- `make ci-local` passed (exit 0) every round, with a different `output_sha256` each time: `95abec1c`, `dd872053`,
  `1c2edaab`, `962319b3`, `2de63268`, `af04ecc2`, and on through round 10.
- The `tail` of rounds 9 and 10 differ only in `pip-build-env-0zgjw4kr` and `pip-build-env-xupwbf45` (setuptools'
  `BuildBackendWarning` lines from the editable install that `make ci-local` performs).
- The session committed no change between rounds 6 and 10. The gate refused every Stop with the same message, which
  says a repeated round lets the session go. The session cannot end except by the dispatcher's own cap.

## 2. What would answer it

A round in which nothing changed but a temporary path is read as no progress. Whether that is a wider mask, or a
fingerprint over the failing checks only, is seldon's choice.
