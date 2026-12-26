"""SEL-324's experiment: the test files squiddy's merge gate ran for REVIEW-019 on 2026-12-26 (gate_run on line 19484 of
its store), run again on the same commit through `gate_plan.run`, with PATH led by /opt/anaconda3/bin as
`scripts/jobs/squiddy_dispatch.sh` leads it. Arg 1: `declared` or `undeclared` (the runner as it was, the control)."""
import json, os, sys
from pathlib import Path

from seldon.core import gate_plan as GP

which, clone, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
squiddy = Path(os.environ["SELDON_PRIMARY_CHECKOUT"]).parent / "squiddy"
rec = json.loads((squiddy / "seldon_events.jsonl").read_text().splitlines()[19483])["payload"]
assert rec["call_site"] == "merge_gate" and rec["failed_files"], rec["call_site"]
env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH")}
env["PATH"] = "/opt/anaconda3/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
env["TMPDIR"] = os.environ["REPLAY_TMPDIR"]
env["PYTHONPATH"] = os.environ["REPLAY_RELEASE"]
plan = GP.alone_plan(clone, rec["commit"], rec["tests"], None, "SEL-324 replay")
assert plan["tree"] == rec["tree"], (plan["tree"], rec["tree"])
gcfg = {"test_command": 'python -m pytest -q -p no:cacheprovider -rfE -m "not integrity" {tests}', "test_root": "tests"}
kw = {"interpreter": str(squiddy / ".venv/bin/python")} if which == "declared" else {}
r = GP.run(clone, plan, gcfg, gate_command=None, timeout_s=1500, log_path=out / f"{which}.log", primary=squiddy, env=env, **kw)
log = Path(r["log_path"]).read_text(errors="replace")
print(json.dumps({"run": which, "commit": rec["commit"], "tree": plan["tree"], "interpreter": r.get("interpreter"),
                  "outcome": r["outcome"], "tests_run": r["tests_run"], "seconds": r["seconds"],
                  "failed_files": r["failed_files"], "recorded_failed_files": rec["failed_files"],
                  "anaconda_named": log.count("/opt/anaconda3/bin/python"),
                  "linkml_missing": log.count("No module named 'linkml_runtime'"),
                  "summary": [x for x in log.splitlines() if " passed" in x][-1:], "load1": r["load1_start"],
                  "steps": r["steps"]}, indent=1))
