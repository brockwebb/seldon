"""SEL-321 Part A, reproduced: a finish is still removing its merged tree when the test session ends.

Copied into a checkout's `tests/` as `test_held_removal.py` and run there alone. `git worktree remove` is a shim that
goes on writing in the tree for HOLD_S before it removes it, as a slow removal and its records do on a loaded machine.
The test's own wait is the one `tests/test_sel098_optimistic_launch.py` has in that checkout.
"""
import os
import shutil

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import qc
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub
from tests.test_sel098_optimistic_launch import _wait_settled

HOLD_S = 20


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_the_session_ends_while_a_finish_removes_its_tree(tmp_path, neo4j_driver, monkeypatch):
    shim = tmp_path / "slow_bin" / "git"
    shim.parent.mkdir()
    shim.write_text("#!/bin/sh\n"
                    'case "$1 $2" in "worktree remove")\n'
                    f'  n=0; end=$(($(date +%s)+{HOLD_S}))\n'
                    '  while [ $(date +%s) -lt $end ]; do mkdir -p "$4/held"; m=0; '
                    'while [ $m -lt 500 ]; do m=$((m+1)); : > "$4/held/$n.$m"; done; n=$((n+1)); done 2>/dev/null;;\n'
                    "esac\n"
                    f'exec "{shutil.which("git")}" "$@"\n')
    shim.chmod(0o755)
    monkeypatch.setenv("PATH", f"{shim.parent}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    p = make_project(tmp_path, dispatch_extra={"max_parallel": 2, "gate_timeout_s": 60})
    add_task(p, "a", "**Exclusive:** no\n**Touches:** out/\n")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}})
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "a", "2026-12-26T00:00:01Z")
    res = run_cli(p, dispatch_group, ["once"])
    assert res.output.count("launching") == 1, res.output
    _wait_settled(p, neo4j_driver, ["a"])
