"""Step 5, one episode: factory's whole-suite gate grew while a written trigger for declaring slices stood unmet.

Prints the comment lines about slices in factory's `seldon.yaml` as it stood at the last commit before the window's
end, the first commit that put them there, and whether any factory script reads `gate_run` seconds (a watch).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

rev = lib.git("factory", "rev-list", "-1", "--before=2026-12-06T07:00:00Z", "main").strip()
text = lib.git("factory", "show", f"{rev}:seldon.yaml")
lines = text.splitlines()
print(f"factory seldon.yaml at {rev[:8]} (last commit before the window's end)")
for i, ln in enumerate(lines):
    if re.search(r"slice|whole suite|full suite", ln, flags=re.I) and ln.lstrip().startswith("#"):
        print(f"  {i+1}: {ln.strip()[:230]}")
    if re.match(r"\s+gate_command:|\s+gate:|\s+slices:", ln):
        print(f"  {i+1}: {ln.rstrip()[:160]}")
first = lib.git("factory", "log", "--reverse", "--format=%h %cI %s", "-S", "slices", "--", "seldon.yaml").splitlines()
print("commits that added or removed the word slices in seldon.yaml:")
for ln in first[:6]:
    print("  ", ln[:150])
readers = [p.name for p in (lib.GITHUB / "factory" / "scripts").glob("*.py") if "gate_run" in p.read_text(errors="replace")]
print(f"factory scripts that name gate_run: {readers}")
