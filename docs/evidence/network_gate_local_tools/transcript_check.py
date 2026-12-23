"""SEL-279: the re-recorded serial transcript equals the pre-change one once exactly the ten new network plant rows are
removed. The method is `docs/evidence/sel136/transcript_check.py`'s.

Usage: python docs/evidence/network_gate_local_tools/transcript_check.py <pre-change fixture> <re-recorded fixture>

The pre-change fixture is `git show f2758429:tests/fixtures/dispatch_serial_transcript.txt` (main when SEL-279 began).
Prints the count of rows removed, the equality, and a planted control (one changed spelling in a kept row) that must
read unequal.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

#: The plants SEL-279 added to `controls._NETWORK_PLANTS`.
PLANTS = (
    "none_monitor_ws", "unlisted_monitor_ws", "listed_monitor_ws", "none_monitor_command",
    "none_agent_remote", "listed_agent_remote", "none_task_remote", "none_agent_worktree",
    "none_workflow_remote", "none_workflow_worktree")
#: One network row of `limits_tried`, as normalised text (its `<HEX-n>` tokens are not JSON): from the `, {` that opens
#: it to the `"spelling": "<name>"}` that closes it (rows serialise with sorted keys, so `spelling` is last), crossing
#: no other row's `spelling`.
ROW = re.compile(r', \{"(?:admit|allowlist)": (?:(?!"spelling": ).)*?'
                 r'"spelling": "(?:' + "|".join(PLANTS) + r')"\}')


def _strip(text: str) -> tuple[str, int]:
    return ROW.subn("", text)


def main(before: str, after: str) -> int:
    old = Path(before).read_text(encoding="utf-8")
    new = Path(after).read_text(encoding="utf-8")
    stripped, n = _strip(new)
    planted, _ = _strip(new.replace('"spelling": "unnamed_mcp"', '"spelling": "unnamed_mcpx"', 1))
    print(f"plant rows removed: {n}")
    print(f"equal once removed: {stripped == old}")
    print(f"planted control reads unequal: {planted != old}")
    return 0 if (n == len(PLANTS) and stripped == old and planted != old) else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
