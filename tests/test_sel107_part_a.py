"""SEL-107 Part A: merge evidence refuses a program named by path, pytest's collection and ini options, `env` and
`dotenv` forms it cannot follow, and a `seldon gate run` whose change set is chosen by the check.

`cc_tasks/2026-12-02_SEL-107_merge_evidence_refuses_a_program_named_by_path_pytests_collection_and_ini_options_and_env_forms_it_cannot_follow.md`;
findings `docs/reviews/2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c/review.md`
F-01 to F-05. Each form below returned `evidential_check(...) == True` before this change.

* F-01: the program word was matched by its basename, so `/tmp/evil/pytest` and `./pytest` were `pytest`.
* F-02: `--collectonly` (pytest's alias of `--collect-only`, `_pytest/main.py`) and `-c`/`--config-file` (an ini whose
  `addopts = --co`) ran no test and counted.
* F-03: `env` and `dotenv` were read through forms the reading did not model: `--unset`, clustered short options,
  `PYTHONPATH`/`PATH` assignments, and a dotenv file's `PYTEST_ADDOPTS`.
* F-04: `seldon gate run --base HEAD` measures an empty change set and passes at once.

Prior art: fail-safe defaults (Saltzer and Schroeder 1975); mutation testing (DeMillo, Lipton and Sayward 1978): every
form this reader accepts runs on SEL-076's green and planted-red trees; every refused form that runs passes on the red
tree, so refusing it is right.
"""
from __future__ import annotations

import os
import sys

import pytest

from seldon.commands import dispatch_worktree as W
from tests.test_sel076_part_a import SELDON_TEMPLATES, TEMPLATE_IDS, TEMPLATE_SETS, _run, _tree

PY = sys.executable

#: REVIEW-009 F-01 to F-04, as the review read them on 2026-12-02 (`review.md`, Verification).
REPORTED = [
    "/tmp/evil/pytest tests/",
    "./pytest",
    "pytest --collectonly",
    "pytest -c fake.ini",
    "pytest tests/ --config-file=x.ini",
    "pytest tests/ --config-file x.ini",
    "pytest tests/ --inifile x.ini",
    "pytest tests/ -qc x.ini",
    "env --unset pytest echo hi",
    "env -iu pytest true",
    "env -iC/tmp pytest",
    "env PYTHONPATH=/x seldon gate run",
    "python -m dotenv -f evil.env run pytest",
    "seldon gate run --base HEAD",
    "seldon gate run --base=HEAD",
]


@pytest.mark.parametrize("templates", TEMPLATE_SETS, ids=TEMPLATE_IDS)
@pytest.mark.parametrize("command", REPORTED)
def test_sel107_part_a_the_reported_forms_are_no_evidence(command, templates, tmp_path):
    (tmp_path / "evil.env").write_text("PYTEST_ADDOPTS=--co\n", encoding="utf-8")
    assert not W.evidential_check(command, templates, cwd=tmp_path), command


# ================================================================== F-01: the program as written

@pytest.mark.parametrize("command,argv0", [
    ("/tmp/evil/pytest tests/", "/tmp/evil/pytest"),
    ("./pytest -q", "./pytest"),
    ("/usr/bin/env pytest", "/usr/bin/env"),
    ("/tmp/evil/python -m pytest", "/tmp/evil/python"),
    ("bin/sh -c pytest", "bin/sh"),
])
def test_sel107_part_a_a_program_with_a_directory_part_is_kept_as_written(command, argv0):
    """`check_argv` executes the literal path, so the reading keeps it: a template names a bare program."""
    assert W.executed_command(command)[0] == argv0
    assert not W.evidential_check(command, SELDON_TEMPLATES)


def test_sel107_part_a_the_module_form_check_argv_builds_still_reads_through():
    """`pytest` runs as `<sys.executable> -m pytest` (`stations.check_argv`); that interpreter, named by its path, is
    the one the runner chose, so it reads through, and so does a bare `python`."""
    assert W.executed_command("pytest tests/") == ["pytest", "tests/"]
    assert W.executed_command(f"{PY} -m pytest tests/") == ["pytest", "tests/"]
    assert W.executed_command("python3 -m pytest tests/") == ["pytest", "tests/"]
    assert W.executed_command("/opt/x/python -m pytest", interpreter="/opt/x/python") == ["pytest"]
    assert W.evidential_check(f"{PY} -m pytest tests/ -q", SELDON_TEMPLATES)


# ================================================================== F-02: pytest's options that run no test

@pytest.mark.parametrize("option", ["--collectonly", "--collect-only", "--co", "-c x.ini", "-cx.ini",
                                    "--config-file=x.ini", "--config-file x.ini", "--inifile=x.ini", "-qc x.ini",
                                    # aliases the declaration test found (`setuponly.py`, `setupplan.py`)
                                    "--setuponly", "--setupplan"])
def test_sel107_part_a_collection_and_config_file_options_are_no_evidence(option):
    assert not W.evidential_check(f"pytest tests/ {option}", None)


def test_sel107_part_a_the_no_test_set_holds_every_spelling_pytest_declares():
    """Read from pytest's own option declarations, not `--help`, which hides aliases: every name declared beside a
    refused one is refused too."""
    import _pytest.mark
    from _pytest import cacheprovider, fixtures, helpconfig, main, setuponly, setupplan
    from _pytest.config.argparsing import Parser
    parser = Parser(_ispytest=True)
    # The modules that declare the refused options (see `_PYTEST_NEVER`'s comment).
    for module in (main, helpconfig, fixtures, cacheprovider, setuponly, setupplan, _pytest.mark):
        module.pytest_addoption(parser)
    groups = [o.names() for g in parser._groups for o in g.options] + [o.names() for o in parser._anonymous.options]
    names = [n for spellings in groups for n in spellings]
    assert "--collectonly" in names and "--config-file" in names
    declared_refused = [s for s in W._PYTEST_NEVER + W._PYTEST_CONFIG_FILE if s in names]
    assert len(declared_refused) == len(W._PYTEST_NEVER) + len(W._PYTEST_CONFIG_FILE) - 1, \
        "every refused spelling but --inifile is one pytest declares"
    for spellings in groups:
        refused = [s for s in spellings if s in W._PYTEST_NEVER or s in W._PYTEST_CONFIG_FILE]
        if refused:
            assert set(spellings) <= set(W._PYTEST_NEVER) | set(W._PYTEST_CONFIG_FILE), spellings


# ================================================================== F-03: env's closed set

@pytest.mark.parametrize("command,reading", [
    ("env --unset pytest echo hi", ["env", "--unset", "pytest", "echo", "hi"]),
    ("env -iu pytest true", ["env", "-iu", "pytest", "true"]),
    ("env -iC/tmp pytest", ["env", "-iC/tmp", "pytest"]),
    ("env -0 pytest", ["env", "-0", "pytest"]),
    ("env - pytest", ["env", "-", "pytest"]),
    ("env -P /tmp/evil pytest", ["env", "-P", "/tmp/evil", "pytest"]),
    ("env PYTHONPATH=/x seldon gate run", ["env", "PYTHONPATH=/x", "seldon", "gate", "run"]),
    ("env PYTHONSTARTUP=x.py pytest", ["env", "PYTHONSTARTUP=x.py", "pytest"]),
    ("env PYTHONHOME=/x pytest", ["env", "PYTHONHOME=/x", "pytest"]),
    ("env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest", ["env", "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1", "pytest"]),
    ("env PATH=/tmp/evil pytest", ["env", "PATH=/tmp/evil", "pytest"]),
    ("env DYLD_INSERT_LIBRARIES=x.dylib pytest", ["env", "DYLD_INSERT_LIBRARIES=x.dylib", "pytest"]),
    ("env -u", ["env", "-u"]),
    # the closed set reads through
    ("env -i pytest -q", ["pytest", "-q"]),
    ("env -u NEO4J_URI pytest -q", ["pytest", "-q"]),
    ("env -u FOO pytest -q", ["env", "-u", "FOO", "pytest", "-q"]),  # SEL-128: `-u` follows the allow-list too
    ("env -- NEO4J_USER=n pytest -q", ["pytest", "-q"]),  # SEL-128: only an allowed name (dispatch.evidence_env_names) reads through
    ("env NEO4J_USER=n NEO4J_PASS=p pytest -q", ["pytest", "-q"]),
    ("env FOO=1 pytest -q", ["env", "FOO=1", "pytest", "-q"]),  # SEL-128: only an allowed name (dispatch.evidence_env_names) reads through
    ("env PYTHONPATH=. pytest -q", ["pytest", "-q"]),
])
def test_sel107_part_a_env_reads_through_only_its_closed_set(command, reading):
    assert W.executed_command(command) == reading


# ================================================================== F-03: dotenv reads its file

def test_sel107_part_a_dotenv_reads_through_only_a_file_it_read_and_found_clean(tmp_path):
    (tmp_path / "clean.env").write_text("NEO4J_PASSWORD=x\nNEO4J_USERNAME=n\n", encoding="utf-8")
    (tmp_path / "evil.env").write_text("NEO4J_URI=x\nexport PYTEST_ADDOPTS=--co\n", encoding="utf-8")
    (tmp_path / "path.env").write_text("PYTHONPATH=/elsewhere\n", encoding="utf-8")
    run = "run -- pytest tests/ -q"
    assert W.evidential_check(f"python -m dotenv -f clean.env {run}", None, cwd=tmp_path)
    assert W.evidential_check(f"python -m dotenv --file=clean.env {run}", None, cwd=tmp_path)
    assert W.evidential_check(f"python -m dotenv -f {tmp_path}/clean.env {run}", None, cwd=tmp_path)
    for bad in ("-f evil.env", "--file evil.env", "-fevil.env", "-f path.env", "-f missing.env", "-x -f clean.env"):
        assert not W.evidential_check(f"python -m dotenv {bad} {run}", None, cwd=tmp_path), bad
    # No cwd: the file cannot be read, so the reading is `dotenv` itself.
    assert not W.evidential_check(f"python -m dotenv -f clean.env {run}", None)
    # Without -f, dotenv reads the working directory's `.env` (python-dotenv's `enumerate_env`).
    assert not W.evidential_check(f"python -m dotenv {run}", None, cwd=tmp_path)
    (tmp_path / ".env").write_text("NEO4J_URI=x\n", encoding="utf-8")
    assert W.evidential_check(f"python -m dotenv {run}", None, cwd=tmp_path)
    (tmp_path / ".env").write_text("PYTEST_PLUGINS=evil\n", encoding="utf-8")
    assert not W.evidential_check(f"python -m dotenv {run}", None, cwd=tmp_path)


# ================================================================== F-04: the gate's change set is its own

@pytest.mark.parametrize("command,evidential", [
    ("seldon gate run", True),
    ("seldon gate run --full", True),
    ("seldon gate run --task abc", False),   # SEL-128 (REVIEW-011 F-05)
    ("seldon gate run --base HEAD", False),
    ("seldon gate run --base=main", False),
    ("seldon gate run --full --base HEAD", False),
])
def test_sel107_part_a_gate_run_refuses_a_base_the_check_chose(command, evidential):
    assert W.evidential_check(command, SELDON_TEMPLATES) is evidential


# ================================================================== the mutation test

@pytest.fixture(scope="module")
def trees(tmp_path_factory) -> dict:
    root = tmp_path_factory.mktemp("sel107_trees")
    out = {name: _tree(root / name, passing) for name, passing in (("green", True), ("red", False))}
    evil = root / "evil"
    evil.mkdir()
    (evil / "pytest").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    os.chmod(evil / "pytest", 0o755)
    for t in out.values():
        (t / "evil.env").write_text("PYTEST_ADDOPTS=--co\n", encoding="utf-8")
        (t / "fake.ini").write_text("[pytest]\naddopts = --co\n", encoding="utf-8")
    out["evil"] = evil
    return out


#: The forms above that run on this host, plus the evidence the reader exists to keep. `{evil}` is a directory holding
#: a `pytest` that exits 0. (`env --unset` is GNU's spelling; macOS's BSD env refuses it, so it is read, not run, here.)
CORPUS = [
    "{evil}/pytest tests/",
    f"{PY} -m pytest tests/ -q -p no:cacheprovider --collectonly",
    f"{PY} -m pytest tests/ -q -p no:cacheprovider -c fake.ini",
    "env -iu pytest true",
    "env PATH={evil} pytest tests/",
    f"{PY} -m dotenv -f evil.env run -- {PY} -m pytest tests/ -q -p no:cacheprovider",
    # kept
    "pytest tests/ -q -p no:cacheprovider",
    f"{PY} -m pytest tests/ -q -p no:cacheprovider",
    f"env PYTHONPATH=. {PY} -m pytest tests/ -q -p no:cacheprovider",
    f"env -i NEO4J_URI=x {PY} -m pytest tests/ -q -p no:cacheprovider",
    f"{PY} -m dotenv -f .env run -- env PYTHONPATH=. {PY} -m pytest tests/ -q -p no:cacheprovider",
    "seldon gate run",
]
#: How many of `CORPUS`'s first entries are the refused forms.
REFUSED = 6


def _concrete(command: str, trees: dict) -> str:
    return command.replace("{evil}", str(trees["evil"]))


@pytest.mark.parametrize("templates", TEMPLATE_SETS, ids=TEMPLATE_IDS)
@pytest.mark.parametrize("command", CORPUS)
def test_sel107_part_a_every_accepted_form_passes_green_and_fails_on_a_planted_red_tree(trees, command, templates):
    concrete = _concrete(command, trees)
    if not W.evidential_check(concrete, templates, cwd=trees["green"]):
        return
    green = _run(concrete, trees["green"], trees["green"])
    assert green["outcome"] == "pass", (command, green.get("tail"))
    red = _run(concrete, trees["red"], trees["green"])
    assert red["outcome"] == "fail", (command, red.get("tail"))


def test_sel107_part_a_the_corpus_keeps_its_evidence(trees):
    accepted = [c for c in CORPUS if W.evidential_check(_concrete(c, trees), SELDON_TEMPLATES, cwd=trees["green"])]
    assert accepted == CORPUS[REFUSED:], accepted


@pytest.mark.parametrize("command", CORPUS[:REFUSED])
def test_sel107_part_a_each_refused_form_passes_on_the_red_tree(trees, command):
    """The negative half: each reported form that runs passes on the red tree, so refusing it is right."""
    concrete = _concrete(command, trees)
    assert _run(concrete, trees["red"], trees["green"])["outcome"] == "pass", command
    assert not W.evidential_check(concrete, SELDON_TEMPLATES, cwd=trees["red"])


# ================================================================== the finish reads the dotenv file in the worktree

def test_sel107_part_a_the_gate_reading_reads_a_dotenv_check_in_the_tree_it_ran_in(tmp_path):
    from seldon.commands import dispatch as S
    from seldon.core import dispatch as D
    from seldon.core import stations as Q
    from seldon.core.events import append_event, make_event
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    append_event(tmp_path, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                                      {"task_id": "t", "child_session_id": "c", "source_file": "cc_tasks/x.md"}))
    checks = [{"command": "python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q",
               "outcome": "pass"}]
    append_event(tmp_path, make_event(Q.EVENT_STOP_GATE, "dispatcher", "accepted",
                                      {"task_id": "t", "child_session_id": "c", "verdict": "pass", "failed": [],
                                       "parts": [{"part": "A", "checks": checks}]}))
    tree = tmp_path / ".claude" / "worktrees" / "w"
    tree.mkdir(parents=True)
    (tree / ".env").write_text("NEO4J_PASSWORD=x\n", encoding="utf-8")
    assert W._check_tree(tmp_path, ".claude/worktrees/w") == tree
    assert W._check_tree(tmp_path, ".claude/worktrees/gone") is None and W._check_tree(tmp_path, None) is None

    def counted(cwd):
        return S._gate_reading(tmp_path, "t", "c", SELDON_TEMPLATES, cwd=cwd)["checks_evidential"]

    assert counted(tree) == 1
    assert counted(None) == 0
    (tree / ".env").write_text("PYTEST_ADDOPTS=--co\n", encoding="utf-8")
    assert counted(tree) == 0
