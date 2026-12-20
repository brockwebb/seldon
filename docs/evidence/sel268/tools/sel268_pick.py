"""SEL-268: read seldon's committed reach table's metadata and pick a sample of fast units to re-record."""
import sys
from pathlib import Path

sys.path.insert(0, ".")
from seldon.core import gate_reach as GR  # noqa: E402

t = GR.read_table(Path("state/reach_table.json.gz"))
print("table commit", t.commit, "recorder", t.recorder, "current recorder", GR.recorder_version(), "units",
      len(t.units))
fast = sorted((s, u) for u, s in t.seconds.items() if 2.0 <= s <= 8.0)
step = max(1, len(fast) // 12)
sample = [u for _, u in fast[::step]][:12]
for u in sample:
    print("sample", u, t.seconds[u], sum(len(q) for q in t.units[u]["reach"].values()))
