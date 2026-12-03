"""SEL-116: the re-recorded serial transcript equals the pre-change one once exactly the `ceiling_absent` keys are removed.

Usage: python docs/evidence/sel116/transcript_check.py <pre-change fixture> <re-recorded fixture>

The pre-change fixture is `git show 32b357e3:tests/fixtures/dispatch_serial_transcript.txt` (main when SEL-116 began).
The scenario's tasks declare `**Spend:** zero model calls.` and no launch has finished when they launch, so no floor is
measured and each `dispatch_launched` now carries `ceiling_absent` (`zero_estimate_no_floor`). Prints the count of keys
removed, the equality, and a planted control (one changed reason) that must read unequal.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

KEY = re.compile(r', "ceiling_absent": \{"estimate": 0, "reason": "zero_estimate_no_floor"\}')


def main(before: str, after: str) -> int:
    old = Path(before).read_text(encoding="utf-8")
    new = Path(after).read_text(encoding="utf-8")
    stripped, n = KEY.subn("", new)
    planted = KEY.sub("", new.replace('"zero_estimate_no_floor"', '"estimate_unreadable"', 1))
    print(f"ceiling_absent keys removed: {n}")
    print(f"equal once removed: {stripped == old}")
    print(f"planted control reads unequal: {planted != old}")
    return 0 if (n == 2 and stripped == old and planted != old) else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
