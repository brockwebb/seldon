"""SEL-183: count `git init` calls (one or two per project built) per test file in the instrumented runs."""
import json

RUNS = [("test_dispatch_launch", "/tmp/sel183/proc.jsonl", 35)]
for stem, n in (("test_dispatch_parallel", 15), ("test_sel054_identity_and_controls", 21),
                ("test_sel098_kept_hold", 13), ("test_sel024_gate_record", 24)):
    RUNS.append((stem, f"/tmp/sel183/instr4/{stem}.proc.jsonl", n))
for stem, path, n in RUNS:
    rows = [json.loads(x) for x in open(path)]
    inits = [r for r in rows if r["kind"] == "git" and r["argv"].split()[:1] == ["init"]]
    bare = [r for r in inits if "--bare" in r["argv"]]
    print(f"{stem}: {len(inits)} git init ({len(bare)} bare) over {n} tests")
