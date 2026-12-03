"""SEL-115: the re-recorded serial transcript equals the pre-change fixture once exactly SEL-115's changes are undone.

The changes: the tool gate's command line gains ` --network-held` (every launch line and the `limits_tried` spec),
and each `limits_tried` record's single untried `network` row is replaced by the network's planted rows. Undoing
them in the new text must give the old text byte for byte; a planted change to one other value must not.

Usage: python docs/evidence/sel115/transcript_check.py <pre-change fixture> <re-recorded fixture>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

OLD_NETWORK_ROW = {"limit": "network", "refused": None, "tried": False,
                   "why": "the Network line reaches a session only as SELDON_NETWORK_ALLOWLIST, read by a consumer's "
                          "fetch helper; seldon sets no host rule of its own, so there is nothing of seldon's to try"}
#: The network rows of a `limits_tried` line: the first row after the spend row up to the end of the rows list.
#: Masked tokens (`<HEX-13>`) make the line not JSON, so it is edited as text. Every network row is sorted-key JSON,
#: so it opens with `{"admit"` or `{"allowlist"`.
_NETWORK_ROWS = re.compile(r'(?<=\}\}, )\{"(?:admit|allowlist)".*?(?=\], "spec")')


def undo(text: str) -> str:
    text = text.replace(" --network-held", "")
    old_row = json.dumps(OLD_NETWORK_ROW, sort_keys=True)
    return "\n".join(_NETWORK_ROWS.sub(lambda _m: old_row, line) if '"event_type": "limits_tried"' in line else line
                     for line in text.split("\n"))


def main(old: Path, new: Path) -> bool:
    before, after = old.read_text(encoding="utf-8"), new.read_text(encoding="utf-8")
    ok = undo(after) == before
    planted = undo(after).replace("## pass: t1 green", "## pass: t1 GREEN", 1)
    return ok and planted != before


if __name__ == "__main__":
    print(main(Path(sys.argv[1]), Path(sys.argv[2])))
