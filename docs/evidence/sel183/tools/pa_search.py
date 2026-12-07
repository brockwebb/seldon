"""SEL-183 Part A step 1: run seldon prior-art search on both arms for each query; append receipts to a file."""
import subprocess
import sys

tree = sys.argv[1]
out = sys.argv[2]
note = "docs/design/AD-041_the_dispatcher_is_layered_into_rules_ports_and_a_thin_pass_and_a_rule_is_tested_where_it_lives.md"
QUERIES = [
    "modular decomposition information hiding",
    "ports and adapters hexagonal architecture",
    "functional core imperative shell",
    "test pyramid test size hermetic",
    "slow tests shared fixture test smell",
    "strangler incremental migration legacy seam",
]
with open(out, "w") as f:
    for q in QUERIES:
        for arm in ("--internal", "--library"):
            argv = [sys.executable, "-m", "seldon", "prior-art", "search", arm, "--note", note, q]
            r = subprocess.run(argv, cwd=tree, capture_output=True, text=True)
            f.write(f"### {q} ({arm[2:]}) rc={r.returncode}\n{r.stdout}\n{r.stderr}\n")
            f.flush()
            print(q, arm, r.returncode, flush=True)
