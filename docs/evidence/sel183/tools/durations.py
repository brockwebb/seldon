"""SEL-183: per-test durations across the three serial runs (JUnit), with mean, min, max, and summary."""
import statistics
import xml.etree.ElementTree as ET

runs = []
for n in (1, 2, 3):
    root = ET.parse(f"/tmp/sel183/run{n}.xml").getroot()
    runs.append({tc.get("name"): float(tc.get("time")) for tc in root.iter("testcase")})
names = sorted(runs[0], key=lambda k: -statistics.mean(r[k] for r in runs))
tot = [sum(r.values()) for r in runs]
print(f"totals: {', '.join(f'{t:.1f}' for t in tot)} s; tests {len(names)}; mean per test "
      f"{statistics.mean(tot)/len(names):.2f} s")
print("| test | run 1 | run 2 | run 3 | mean |")
print("|---|---:|---:|---:|---:|")
for k in names:
    v = [r[k] for r in runs]
    print(f"| `{k}` | {v[0]:.1f} | {v[1]:.1f} | {v[2]:.1f} | {statistics.mean(v):.1f} |")
