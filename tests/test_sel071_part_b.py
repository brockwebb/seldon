"""SEL-071 Part B: REVIEW-002 F-17 to F-21, configuration and adopters.

- F-17: `dispatch.premises` and `registration.reference_class.command` named `/opt/anaconda3/bin/python` and
  `/Users/brock/GitHub/factory/...`. Both now resolve `{python}` and kit-relative words (`hive.resolve_argv`), and
  `seldon.yaml` names no machine's paths there.
- F-18: the README said the Neo4j tests fail when `.env` is sourced, CLAUDE.md that they are silently skipped; neither
  listed the tests that need sibling checkouts. The fixture fails (conftest); both say so, and the README lists them.
- F-19: `pyproject.toml`'s comment named floors (3.8, 3.16) the pins did not carry (3.0, 3.12).
- F-20: `evaluate_queue` took a `view` it deleted; it is dropped.
- F-21: `desktop_commit.scan.command` resolved against the working directory, not the primary checkout.

Each test was run red at the base before the fix (SEL-071 RESULT).
"""
from __future__ import annotations

import inspect
import os
import re
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

KIT = Path(__file__).resolve().parents[1]
TESTS = KIT / "tests"


def _machine_paths(words) -> list:
    """Words that name one machine: an absolute path to a user's home or an interpreter install."""
    return [w for w in words if re.match(r"^(/Users/|/home/|/opt/)", str(w))]


# ------------------------------------------------------------------------------------------------ F-17

def test_sel071_part_b_project_premises_resolve_the_interpreter_and_kit_relative_paths(tmp_path):
    from seldon.core import lane as LN

    base = tmp_path / "kit"
    (p,) = LN.load_premises([{"statement": "grant has room",
                              "check": "{python} ../factory/scripts/cost_manager.py status --project seldon/x"}],
                            base=base)
    assert shlex.split(p["check"]) == [sys.executable, str(tmp_path / "factory" / "scripts" / "cost_manager.py"),
                                       "status", "--project", "seldon/x"]


def test_sel071_part_b_project_premises_without_a_base_are_as_written():
    from seldon.core import lane as LN

    (p,) = LN.load_premises([{"statement": "s", "check": "test -f ../x"}])
    assert p["check"] == "test -f ../x"


def test_sel071_part_b_seldons_premises_and_reference_class_name_no_machines_paths():
    raw = yaml.safe_load((KIT / "seldon.yaml").read_text(encoding="utf-8"))
    for p in raw["dispatch"].get("premises") or []:
        assert not _machine_paths(shlex.split(p["check"])), p["check"]
    command = raw["registration"]["reference_class"]["command"]
    assert not _machine_paths(command), command
    doc = (KIT / "seldon" / "core" / "reference_class.py").read_text(encoding="utf-8")
    assert "/opt/anaconda3" not in doc


def test_sel071_part_b_seldons_premise_resolves_to_this_interpreter_and_the_factory_beside_the_primary():
    from seldon.core import dispatch as D
    from seldon.core import worktree as WT

    cfg = D.load_dispatch_config(KIT)
    script = os.path.normpath(WT.anchor(KIT) / ".." / "factory" / "scripts" / "cost_manager.py")
    (premise,) = cfg["premises"]
    assert shlex.split(premise["check"])[:2] == [sys.executable, script]


def test_sel071_part_b_reference_class_resolves_the_interpreter_and_a_kit_relative_argument(tmp_path):
    from seldon.core import reference_class as RC

    (tmp_path / "kit").mkdir()
    s = RC.settings(tmp_path / "kit", {"registration": {"reference_class": {
        "command": ["{python}", "../factory/scripts/estimate.py", "{task}", "--from-state", "a/b"]}}})
    assert s["command"] == [sys.executable, str(tmp_path / "factory" / "scripts" / "estimate.py"), "{task}",
                            "--from-state", "a/b"]


# ------------------------------------------------------------------------------------------------ F-18

def _sibling_dependent_tests() -> list:
    """Test files that need a checkout or an install beside seldon: squiddy (`squiddy_premise.require`, an
    `importorskip` of a squiddy module, the real kit's squiddy) or factory."""
    marks = ("from tests.squiddy_premise import require", 'pytest.importorskip("squiddy', "REAL_SQUIDDY",
             "not checked out beside seldon")
    return sorted(p.name for p in TESTS.glob("test_*.py") if any(m in p.read_text(encoding="utf-8") for m in marks)
                  and p.name != Path(__file__).name)


def test_sel071_part_b_readme_and_claude_md_agree_that_the_neo4j_tests_fail():
    readme = (KIT / "README.md").read_text(encoding="utf-8")
    claude = (KIT / "CLAUDE.md").read_text(encoding="utf-8")
    conftest = (TESTS / "conftest.py").read_text(encoding="utf-8")
    assert "FAIL (not skip)" in conftest, "the premise of this test: the Neo4j fixture fails"
    assert "silently skip" not in claude
    for text in (readme, claude):
        assert "SELDON_TESTS_ALLOW_NEO4J_SKIP" in text


def test_sel071_part_b_readme_lists_the_tests_that_need_sibling_checkouts():
    readme = (KIT / "README.md").read_text(encoding="utf-8")
    found = _sibling_dependent_tests()
    assert len(found) >= 5, found
    missing = [name for name in found if name not in readme]
    assert not missing, missing
    assert "SELDON_TESTS_ALLOW_NO_SQUIDDY" in readme


# ------------------------------------------------------------------------------------------------ F-19

def test_sel071_part_b_pyprojects_floors_are_the_ones_its_comment_names():
    text = (KIT / "pyproject.toml").read_text(encoding="utf-8")
    dev = tomllib.loads(text)["project"]["optional-dependencies"]["dev"]
    floors = dict(re.match(r"^([A-Za-z0-9_-]+)>=([0-9.]+)$", d).groups() for d in dev)
    comment = text[text.index("SEL-063 (REVIEW-001 F-31)"):text.index('"pytest-xdist')]
    named = re.findall(r"\b(\d+\.\d+)\b", comment)
    assert named == [floors["pytest-xdist"], floors["pytest-randomly"]], (named, floors)


# ------------------------------------------------------------------------------------------------ F-20

def test_sel071_part_b_evaluate_queue_takes_no_view_it_ignores():
    from seldon.commands import dispatch as S

    sig = inspect.signature(S.evaluate_queue)
    assert "view" not in sig.parameters
    assert "`view`" not in (S.evaluate_queue.__doc__ or "")
    for path in (KIT / "seldon" / "commands").glob("dispatch*.py"):
        assert "view=" not in "".join(ln for ln in path.read_text(encoding="utf-8").splitlines(keepends=True)
                                      if "evaluate_queue(" in ln), path.name


# ------------------------------------------------------------------------------------------------ F-21

def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def test_sel071_part_b_the_secret_scan_command_resolves_against_the_primary_from_a_worktree(tmp_path):
    from seldon.core import desktop_commit as DC

    primary = tmp_path / "proj"
    primary.mkdir()
    _git(primary, "init", "-q", "-b", "main")
    (primary / "README.md").write_text("x\n")
    _git(primary, "add", "README.md")
    _git(primary, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null",
         "commit", "-q", "-m", "init")
    tree = primary / ".claude" / "worktrees" / "w1"
    _git(primary, "worktree", "add", "-q", "-b", "worktree-w1", str(tree))
    config = {"desktop_commit": {"roots": {"handoffs/": "handoff"},
                                 "scan": {"roots": ["handoffs/"],
                                          "command": ["../squiddy/.venv/bin/python", "-m", "squiddy.secret_scan"]}}}
    from_tree = DC.settings(tree, config).scan_command
    from_primary = DC.settings(primary, config).scan_command
    want = os.path.normpath(primary.resolve() / ".." / "squiddy" / ".venv" / "bin" / "python")
    assert from_tree[0] == want, from_tree
    assert from_primary[0] == os.path.normpath(primary / ".." / "squiddy" / ".venv" / "bin" / "python")
    assert from_tree[1:] == ["-m", "squiddy.secret_scan"]
