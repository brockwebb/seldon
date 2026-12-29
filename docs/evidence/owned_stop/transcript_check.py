"""SEL-364: the re-recorded serial transcript equals the one before it once the two finishes' `left_running` are removed.

Usage: python docs/evidence/owned_stop/transcript_check.py <pre-change fixture> <re-recorded fixture>
The pre-change fixture is `git show 3129d853:tests/fixtures/dispatch_serial_transcript.txt`."""
import re
import sys
from pathlib import Path

old, new = (Path(a).read_text(encoding="utf-8") for a in sys.argv[1:3])


def bare(text):
    return re.subn(r', "left_running": \[\]|"left_running": \[\], ', "", text)


now, removed = bare(new)
control = bare(new.replace('"outcome": "merged"', '"outcome": "mergex"', 1))[0] != old
print(f"keys removed: {removed}\nequal once removed: {old == now}\nplanted control reads unequal: {control}")
sys.exit(0 if removed == 2 and old == now and control else 1)
