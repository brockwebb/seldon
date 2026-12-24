"""SEL-284 Part B: what factory's gate plans for a new scripts/new_extract.toml, on a throwaway clone of factory.

    PYTHONPATH=<seldon tree> python factory_probe.py <factory checkout>

Factory is only read (`git clone --shared` into a temporary directory). Two plans: with factory's `source_readers` as
declared, and with the two entries SEL-284's RESULT names added to the clone's configuration in memory."""
import copy
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from seldon.core import gate_plan as GP

NEW = "scripts/new_extract.toml"
ADD = {"tests/test_fac120.py": ["scripts/*.toml", "scripts/*.yaml"],
       "tests/test_extract_settings_say_the_kit_settles_its_own_spend.py": ["scripts/*_extract.toml"]}


def git(cwd, *a):
    return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "user.name=t", "-c", "user.email=t@t", *a],
                          cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


with tempfile.TemporaryDirectory() as tmp:
    c = Path(tmp) / "factory"
    git(tmp, "clone", "-q", "--shared", "--branch", "main", sys.argv[1], str(c))
    print("factory main", git(c, "rev-parse", "--short=10", "HEAD"))
    git(c, "checkout", "-q", "-b", "feat")
    (c / NEW).write_text("a = 1\n", encoding="utf-8")
    git(c, "add", NEW)
    git(c, "commit", "-q", "-m", "probe")
    d = yaml.safe_load((c / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    for label, add in (("as declared", {}), ("with the two entries", ADD)):
        gate = copy.deepcopy(d["gate"])
        gate["coverage_map"]["source_readers"].update(add)
        p = GP.plan(c, GP.load_gate_config(gate, d["gate_command"]), base="main", gate_command=d["gate_command"],
                    events=[], branch="feat")
        print(f"{label}: tier {p['tier']}, {p['reason']}\n  {NEW}: {p['reach']['paths'].get(NEW)}\n"
              f"  of the two readers, selected: {sorted(set(ADD) & set(p['tests'])) or 'none'}")
