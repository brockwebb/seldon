"""SEL-183: per file, the seconds in setup (the fixture) against the whole, from the instrumented runs' test logs."""
import json

RUNS = [("test_dispatch_launch", "/tmp/sel183/tests.jsonl")]
for stem in ("test_dispatch_parallel", "test_sel054_identity_and_controls", "test_sel098_kept_hold",
             "test_sel024_gate_record"):
    RUNS.append((stem, f"/tmp/sel183/instr4/{stem}.tests.jsonl"))
S = W = 0.0
for stem, path in RUNS:
    rows = [json.loads(x) for x in open(path)]
    s = sum(r["phases"].get("setup", {}).get("s", 0) for r in rows)
    w = sum(r["t1"] - r["t0"] for r in rows)
    S, W = S + s, W + w
    print(f"{stem}: setup {s:.0f} s of {w:.0f} s ({s/w:.0%}), {s/len(rows):.2f} s a test")
print(f"all five: setup {S:.0f} s of {W:.0f} s ({S/W:.0%})")
