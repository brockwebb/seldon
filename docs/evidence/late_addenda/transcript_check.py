"""SEL-287: the re-recorded serial transcript equals the pre-change one once `addenda_not_given` goes from its two finishes.

Usage: python docs/evidence/late_addenda/transcript_check.py <pre-change fixture> <re-recorded fixture>
The pre-change fixture is `git show 407dbaee:tests/fixtures/dispatch_serial_transcript.txt`. A planted change to one kept
outcome must read unequal."""
import sys
from pathlib import Path

KEY = '"addenda_not_given": [], '
old, new = (Path(a).read_text(encoding="utf-8") for a in sys.argv[1:3])
n, equal = new.count(KEY), new.replace(KEY, "") == old
control = new.replace('"outcome": "merged"', '"outcome": "mergex"', 1).replace(KEY, "") != old
print(f"keys removed: {n}\nequal once removed: {equal}\nplanted control reads unequal: {control}")
sys.exit(0 if n == 2 and equal and control else 1)
