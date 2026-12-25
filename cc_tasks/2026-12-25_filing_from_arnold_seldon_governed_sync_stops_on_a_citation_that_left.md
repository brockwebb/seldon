# Filing from arnold: `seldon governed sync` stops on a citation that left its document

**Kind:** filing
**Filed by:** arnold
**Status:** proposed
**Date:** 2026-12-25. Written by arnold task 351ecc92, whose limits rule out changing seldon.

## Observed

arnold's nightly catalog job ran `seldon governed sync` at 04:17 on 2026-12-25, after 99 documents were taken in, 20 of them gone from the repository. It exited 1:

> seldon.core.state.InvalidStateTransition: Invalid transition for 'Citation': 'proposed' → 'retired'. Valid transitions from 'proposed': ['verified']

The traceback ends in `retire_absent_children` (`seldon/core/governed.py:993`). The children sorted after that citation were not retired, and every later full sync meets the same citation again.

## Cause

`retire_absent_children` means to leave a type without a `retired` state alone and count it: its comment names `Citation`. It catches `ValueError`. `InvalidStateTransition` (`seldon/core/state.py:8`) is a plain `Exception` and has been since `0c11194a` (2026-03-14), so that branch never runs for this case.

## What arnold asks

1. Catch `InvalidStateTransition` there, as the comment intends.
2. A test: a governed `Citation` in state `proposed` that the ledger no longer holds is counted under `Citation (no retired state)`, and an absent `Section` sorted after it is still retired. It fails today.

Not checked: whether other callers of `transition_state` catch `ValueError` for the same purpose.

## How arnold will see that it worked

`com.arnold.governed-catalog` ends with exit 0, and `make check` there no longer shows its FAILED line.
