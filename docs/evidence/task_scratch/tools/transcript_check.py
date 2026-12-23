"""SEL-283: the re-recorded serial transcript equals the pre-change one once exactly the scratch folder's traces go.

Usage: python docs/evidence/task_scratch/tools/transcript_check.py <pre-change fixture> <re-recorded fixture>

The pre-change fixture is `git show bb833263:tests/fixtures/dispatch_serial_transcript.txt`. Removed from the new one:
the `scratch` key of each `dispatch_launched` (2), the `sweep: removed scratch` line (1) the `scratch_removed`
record (1), and its name and count in the commit subject that carries it (2: the pass's output and the log). HEX and UUID tokens are read without their numbers, since a removed record's own tokens shift them. A
planted change to one kept outcome must read unequal."""
import re
import sys
from pathlib import Path


def plain(text: str) -> str:
    return re.sub(r"<(HEX|UUID)-\d+>", r"<\1>", text)


def strip(text: str) -> tuple:
    text, keys = re.subn(r'"scratch": "<SCRATCH>", (?="source_file")', "", text)
    text, said = re.subn(r"(?m)^sweep: removed scratch <SCRATCH>\n", "", text)
    text, records = re.subn(r'(?m)^\{.*"event_type": "scratch_removed".*\n', "", text)
    text, subjects = re.subn(r"worktree_removed, scratch_removed (<HEX-\d+>) — 3 line", r"worktree_removed \1 — 2 line", text)
    return plain(text), (keys, said, records, subjects)


old, new = (Path(a).read_text(encoding="utf-8") for a in sys.argv[1:3])
got, counts = strip(new)
planted, _ = strip(new.replace('"outcome": "merged"', '"outcome": "mergex"', 1))
equal, control = got == plain(old), planted != plain(old)
print(f"removed (keys, lines, records, subjects): {counts}\nequal once removed: {equal}\nplanted control reads unequal: {control}")
sys.exit(0 if equal and control and counts == (2, 1, 1, 2) else 1)
