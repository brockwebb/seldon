"""SEL-187 step 5: SEL-169 seeds S21, S13, S14 and S15, re-run after the seam, each alone (SEL-184 tools/seeds_rerun.py, its seeds and targets changed).

Same seed form as `docs/evidence/sel163/tools/seeds.py` (`guard`, `_apply_one`: raise `RuntimeError("SEL169_SEED_<id>")`
at the top of the function when `<switch dir>/<id>` exists), applied to a `git archive` copy of this branch's HEAD, so
the worktree is never seeded. Each seed is switched on alone and its target files run; a failing test belongs to the
seed when its failure text names the seed. A run with no seed on comes first, so a failure without the seed is shown.

Usage: python seeds_rerun.py <worktree> <out dir>
"""
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

tree, out = Path(sys.argv[1]), Path(sys.argv[2])
clone, sw = out / "clone", out / "seeds_on"
SEEDS = [{"id": "S21", "path": "tests/dispatch_scaffold.py", "function": "install_commit_gate"},
         {"id": "S13", "path": "seldon/commands/hooks.py", "function": "hooks_pre_commit"},
         {"id": "S14", "path": "seldon/commands/hooks.py", "function": "hooks_commit_msg"},
         {"id": "S15", "path": "seldon/commands/hooks.py", "function": "hooks_prepare_commit_msg"}]
#: Every seed runs against the same files: SEL-184's two S21 files (its 39 catchers are compared by name), this task's
#: equality test, and two of SEL-183's five whose projects are now copied (`test_dispatch_parallel`,
#: `test_sel098_kept_hold`), so a break is shown to reach a copied project and not only a built one.
FILES = ["tests/test_dispatch_launch.py", "tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py",
         "tests/test_sel187_a_copied_scaffold_project_equals_a_built_one.py", "tests/test_dispatch_parallel.py",
         "tests/test_sel098_kept_hold.py"]
TARGETS = {s["id"]: FILES for s in SEEDS}


def guard(sid):
    return (f'if __import__("os").path.exists("{sw}/{sid}"):  # SEL-169 seed\n'
            f'    raise RuntimeError("SEL169_SEED_{sid}")\n')


def apply_one(s):
    import ast
    f = clone / s["path"]
    lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
    for node in ast.walk(ast.parse("".join(lines))):
        if isinstance(node, ast.FunctionDef) and node.name == s["function"]:
            body0 = node.body[0]
            if (isinstance(body0, ast.Expr) and isinstance(getattr(body0, "value", None), ast.Constant)
                    and isinstance(body0.value.value, str) and len(node.body) > 1):
                body0 = node.body[1]
            indent = re.match(r"\s*", lines[body0.lineno - 1]).group(0)
            lines.insert(body0.lineno - 1, "".join(indent + ln + "\n" for ln in guard(s["id"]).splitlines()))
            break
    else:
        raise SystemExit(f"{s['id']}: {s['function']} not found")
    f.write_text("".join(lines), encoding="utf-8")


def failing(junit):
    res = {}
    for tc in ET.parse(junit).getroot().iter("testcase"):
        bad = [c for c in tc if c.tag in ("failure", "error")]
        if bad:
            text = " ".join((c.get("message") or "") + (c.text or "") for c in tc)
            res[f"{tc.get('classname')}::{tc.get('name')}"] = "SEL169_SEED_" in text and re.findall(
                r"SEL169_SEED_S\d\d", text)[0] or "no seed named"
    return res


if clone.exists():
    shutil.rmtree(clone)
clone.mkdir(parents=True)
subprocess.run(f"git -C {tree} archive HEAD | tar -x -C {clone}", shell=True, check=True)
shutil.copy(tree / ".env", clone / ".env")
for s in SEEDS:
    apply_one(s)
sw.mkdir(parents=True, exist_ok=True)
env = {**os.environ, "PYTHONPATH": str(clone), "SELDON_PRIMARY_CHECKOUT": str(clone)}
report = {}
for sid, on in [("none", [])] + [(s["id"], [s["id"]]) for s in SEEDS]:
    for f in sw.iterdir():
        f.unlink()
    for i in on:
        (sw / i).write_text("on\n")
    targets = sorted({t for v in TARGETS.values() for t in v}) if sid == "none" else TARGETS[sid]
    junit = out / f"{sid}.xml"
    rc = subprocess.run([sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest",
                         *targets, "-q", "-p", "no:cacheprovider", "-p", "no:randomly", f"--junitxml={junit}"],
                        cwd=clone, env=env, stdout=open(out / f"{sid}.log", "w"), stderr=subprocess.STDOUT).returncode
    report[sid] = {"rc": rc, "targets": targets, "failing": failing(junit)}
    print(sid, "rc", rc, "failing", len(report[sid]["failing"]), flush=True)
for f in sw.iterdir():
    f.unlink()
(out / "seeds_report.json").write_text(json.dumps(report, indent=1))
print("SEEDS DONE", flush=True)
