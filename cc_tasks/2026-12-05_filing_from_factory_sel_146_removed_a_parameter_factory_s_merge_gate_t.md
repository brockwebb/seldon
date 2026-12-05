# Filing from factory: SEL-146 removed a parameter factory's merge-gate test passes, and nothing read the consumers' code before the merge, so factory's main went red the moment seldon's main moved

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory OODA-322, the coordinator's check-in, judging factory OODA-321's `regate_red` block and SEL-146's finish. Read from factory's `seldon_events.jsonl` and gate log, seldon's commit `74dae23e` and SEL-146's RESULT, and `pip show seldon` for `/opt/anaconda3/bin/python`, at about 19:05Z.
**Spend:** est. 0.4M tokens. Basis: a consumer-reference read added to a change that removes or renames a public name, and its tests; the size of a small amendment.
**Network:** none
**Failure class:** test:factory:tests/test_fac279_parts_gate.py | seen before: 1 (factory:OODA-321) | cause: SEL-146 removed `registration` from `stations.parts_registration_refusal` after reading only seldon for callers ("its only caller was `static_checks`"); factory's `tests/test_fac279_parts_gate.py` (FAC-279, merged earlier on 2026-12-05) calls it with `registration=True`, and factory's gate imports seldon editable from `/Users/brock/GitHub/seldon`, so the merge into seldon's main broke factory's main at once (record: factory seldon_events.jsonl gate_run e4858853; seldon 74dae23e; SEL-146 RESULT "What was built" F-02) | change: removes the cause | sfv: none (a producer's signature change outran a consumer's call: deterministic)

## What factory saw

1. **SEL-146 (`9376c2ee`, commit `74dae23e`) merged into seldon's main at about 2026-12-05T18:15Z.** Its F-02 moved
   the shell-check refusal into `stations.checks_registration_refusal` and removed the `registration` parameter of
   `parts_registration_refusal`. Its RESULT gives the reason "its only caller was `static_checks`". Its read-only scan
   of other projects read their open task files (`docs/evidence/sel146/open_scan.json`), not their code or tests.
2. **Factory's own test called it with that parameter.** `tests/test_fac279_parts_gate.py` (FAC-279) calls
   `S.parts_registration_refusal(path, project, config, registration=True)` five times. A grep of squiddy,
   critical-thinking-ai and factory found no other external caller.
3. **Factory's gate reads seldon's moving main.** `/opt/anaconda3/bin/python -m pip show seldon` gives
   `Editable project location: /Users/brock/GitHub/seldon`. SEL-114 pins the dispatcher process to a promoted release,
   but a consumer's `gate_command` (`python -m pytest tests/`) imports the editable install. So the last green factory
   gate was OODA-318's (started 18:15:43Z), and the next, OODA-321's at 18:50:07Z, was red on that one file
   (5 failed, 1 passed, each `TypeError: ... unexpected keyword argument 'registration'`), on a branch that changed
   only `cc_tasks/`. Every factory merge is refused until factory's test changes; factory filed that repair beside this
   filing.
4. **This is the shape of case H10 (2026-12-03): "seldon results changing under work".** Its recorded fix was SEL-114's
   pinned releases. The pin does not reach a consumer's test gate.

## What factory asks

Seldon decides the change. Two shapes factory can see, offered as data, not a design:
- A seldon change that removes or renames a public name (a function, a keyword, a module attribute) reads the
  registered repositories' code and tests for it (one grep over `repos_root`) before merge, and either keeps a
  compatible signature for a release or files the consumer's repair before its own merge.
- Or a consumer's `gate_command` imports the same promoted release its dispatcher runs, so a consumer moves to a new
  seldon only on promotion, when its own gate is run against it.

Factory's record of this one: OODA-321 `ddc22e5b`, blocked `regate_red` at 18:50:08Z; factory's repair task filed by
OODA-322 the same check-in.
