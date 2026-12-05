# SEL-140 evidence: above the band at registration

- `verdict_work_actuals.txt`: copied unchanged from factory `docs/evidence/diag002/verdict_work_actuals.txt` at factory
  commit `8955783e` (2026-12-02), written by factory DIAG-002's `verdict_work_actuals.py`: each verdict task's meter
  tokens at its last stop gate. The basis of `seldon/core/verdict_work.py` `SPEND_TOKENS_DEFAULT`.
- `spend_per_note.md`: the per-note arithmetic from that file.
- `red_before_fix.txt`: `tests/test_above_band_at_registration.py` before the change (8 failed, 4 passed: the four that
  passed pin behaviour that was already right and must stay so: at-band registers, a filing is exempt, the
  dispatcher's own static checks do not refuse above-band, the pass refuses it on c4).
