# SEL-295 Part A: what is predicted, written before the replay was run and before anything was built

Date: 2026-12-24. The rule: after the coordination lane, finished work waiting to land and a fix for a recurred fault, a
task whose author line opens with a thread he speaks in goes before the rest, first filed first within each class.

**Replay.** The last 14 days in factory, seldon, squiddy and critical-thinking-ai (`replay.py`). The launch slots that
happened are kept; only which waiting task takes each slot changes.

**Predicted**
- Asked tasks, factory: the 80th percentile of the wait from filing to launch falls by at least a third, and the
  longest wait falls. The median moves little (it is already near 0.5 h).
- The rest, in each repository: the 80th percentile grows by less than a quarter.
- Seldon and squiddy change little: few tasks there are asked ones.

**Refuted if**
- in any repository the rest's 80th percentile grows by more than half (the task's stop condition), or
- factory's asked 80th percentile does not fall.
