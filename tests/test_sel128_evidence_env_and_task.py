"""SEL-128 Part A: merge evidence allows named launcher variables only, and refuses a gate run for another task.

`cc_tasks/2026-12-03_SEL-128_merge_evidence_refuses_bash_env_home_and_a_gate_run_for_another_task.md`; findings
`docs/reviews/2026-12-03_REVIEW-011_review_1912_changed_lines_of_seldon_code_merged_since_aa3a642d/review.md` F-04 and
F-05. Each reported form returned `evidential_check(...) == True` before this change.

* F-04: an `env` assignment (and a `dotenv run` file's variable) was refused by a deny-list of name prefixes
  (`PYTEST_`, `PYTHON`, `LD_`, `DYLD_`, `PATH`), which missed `BASH_ENV` (bash reads and runs that file before a
  non-interactive shell's `-c` string: the bash manual, "Bash Variables") and `HOME` (Python's user site directory,
  whose `usercustomize` is imported at startup, sits under `HOME`: the `site` module documentation). The reading now
  allows a name only when `dispatch.evidence_env_names` holds it (default: the Neo4j connection names seldon reads,
  `seldon.config`), or the assignment is `PYTHONPATH=.`.
* F-05: `seldon gate run --task <stem>` picks the task text the gate plan reads, so a session could name another
  task's scoped plan as its own evidence.

Prior art: fail-safe defaults (Saltzer and Schroeder 1975): name what is allowed, not what is refused.
"""
from __future__ import annotations

import sys

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from tests.dispatch_scaffold import make_project
from tests.test_sel076_part_a import SELDON_TEMPLATES, TEMPLATE_IDS, TEMPLATE_SETS, _run

PY = sys.executable

#: REVIEW-011 F-04, as the review's probe read them on 2026-12-03.
REPORTED_ENV = [
    "env BASH_ENV=/tmp/evil.sh bash -c 'pytest tests/'",
    "env HOME=/tmp/evil pytest tests/",
    "env HOME=/tmp/evil python -m pytest tests/",
]


@pytest.mark.parametrize("templates", TEMPLATE_SETS, ids=TEMPLATE_IDS)
@pytest.mark.parametrize("command", REPORTED_ENV)
def test_sel128_part_a_the_reported_env_forms_are_no_evidence(command, templates, tmp_path):
    assert not W.evidential_check(command, templates, cwd=tmp_path), command


@pytest.mark.parametrize("templates", TEMPLATE_SETS, ids=TEMPLATE_IDS)
@pytest.mark.parametrize("line", ["BASH_ENV=/tmp/evil.sh", "HOME=/tmp/evil", "export HOME=/tmp/evil"])
def test_sel128_part_a_the_same_names_in_a_dotenv_file_are_no_evidence(line, templates, tmp_path):
    (tmp_path / "evil.env").write_text(f"NEO4J_PASSWORD=x\n{line}\n", encoding="utf-8")
    for command in ("python -m dotenv -f evil.env run -- bash -c 'pytest tests/'",
                    "python -m dotenv -f evil.env run -- pytest tests/",
                    f"{PY} -m dotenv -f evil.env run -- env PYTHONPATH=. {PY} -m pytest tests/ -q"):
        assert not W.evidential_check(command, templates, cwd=tmp_path), (line, command)


@pytest.mark.parametrize("command", [
    "seldon gate run --task some_other_stem",
    "seldon gate run --task=some_other_stem",
    "seldon gate run --full --task abc",
])
def test_sel128_part_a_a_gate_run_for_a_named_task_is_no_evidence(command):
    assert not W.evidential_check(command, SELDON_TEMPLATES), command


# ================================================================== the guard: seldon's own checks keep their reading

@pytest.mark.parametrize("templates", TEMPLATE_SETS, ids=TEMPLATE_IDS)
def test_sel128_part_a_the_tree_assignment_and_plain_pytest_stay_evidence(templates):
    assert W.evidential_check("env PYTHONPATH=. pytest tests/", templates)
    assert W.evidential_check(f"env PYTHONPATH=. {PY} -m pytest tests/ -q -p no:cacheprovider", templates)
    assert W.evidential_check("pytest tests/", templates)


def test_sel128_part_a_plain_gate_runs_stay_evidence():
    assert W.evidential_check("seldon gate run", SELDON_TEMPLATES)
    assert W.evidential_check("seldon gate run --full", SELDON_TEMPLATES)


def test_sel128_part_a_seldons_dotenv_check_stays_evidence(tmp_path):
    """seldon's `.env` sets the Neo4j credentials (`seldon.config.NEO4J_CREDENTIAL_ENV_PAIRS`); its 71 dotenv check
    lines must read as before."""
    (tmp_path / ".env").write_text("NEO4J_USERNAME=neo4j\nNEO4J_PASSWORD=x\nNEO4J_URI=bolt://localhost:7687\n"
                                   "NEO4J_USER=neo4j\nNEO4J_PASS=x\n", encoding="utf-8")
    command = f"{PY} -m dotenv -f .env run -- env PYTHONPATH=. {PY} -m pytest tests/ -q -p no:cacheprovider"
    for templates in TEMPLATE_SETS:
        assert W.evidential_check(command, templates, cwd=tmp_path)


# ================================================================== the allow-list

@pytest.mark.parametrize("command", [
    "env FOO=1 pytest tests/",
    "env SELDON_TESTS_ALLOW_NEO4J_SKIP=1 pytest tests/",
    "env -i FOO=1 pytest tests/",
    "env -- ENV=/tmp/evil.sh pytest tests/",
    "env PYTHONPATH=./x pytest tests/",
    # `-u` removes a variable; removing `PYTHONPATH` (the tree `stations.tree_path` put first) makes a test's
    # subprocess import the installed seldon, so `-u` follows the same allow-list.
    "env -u PYTHONPATH pytest tests/",
    "env -u FOO pytest tests/",
])
def test_sel128_part_a_a_name_the_allow_list_does_not_hold_is_no_evidence(command):
    assert not W.evidential_check(command, SELDON_TEMPLATES)
    assert W.executed_command(command)[0] == "env"


def test_sel128_part_a_a_declared_name_reads_through(tmp_path):
    names = D.load_evidence_env_names(["FOO"])
    assert W.evidential_check("env FOO=1 pytest tests/", SELDON_TEMPLATES, env_names=names)
    assert not W.evidential_check("env BAR=1 pytest tests/", SELDON_TEMPLATES, env_names=names)
    # A declared list replaces the default: the default's names are no longer allowed unless declared.
    assert not W.evidential_check("env NEO4J_PASSWORD=x pytest tests/", SELDON_TEMPLATES, env_names=names)
    assert W.evidential_check("env NEO4J_PASSWORD=x pytest tests/", SELDON_TEMPLATES)
    assert W.evidential_check("env -u NEO4J_URI pytest tests/", SELDON_TEMPLATES)
    assert W.evidential_check("env -u FOO pytest tests/", SELDON_TEMPLATES, env_names=names)
    (tmp_path / "f.env").write_text("FOO=1\n", encoding="utf-8")
    run = "python -m dotenv -f f.env run -- pytest tests/"
    assert W.evidential_check(run, SELDON_TEMPLATES, cwd=tmp_path, env_names=names)
    assert not W.evidential_check(run, SELDON_TEMPLATES, cwd=tmp_path)


def test_sel128_part_a_the_default_is_the_neo4j_names_seldon_reads():
    from seldon.config import NEO4J_CREDENTIAL_ENV_PAIRS
    expected = {"NEO4J_URI", *(n for pair in NEO4J_CREDENTIAL_ENV_PAIRS for n in pair)}
    assert set(D.DEFAULT_EVIDENCE_ENV_NAMES) == expected
    assert D.load_evidence_env_names(None) == D.DEFAULT_EVIDENCE_ENV_NAMES


@pytest.mark.parametrize("value", ["FOO", [], ["FOO", 3], ["1FOO"], ["FOO=1"], ["BASH_ENV"], ["HOME"], ["ENV"],
                                   ["PATH"], ["PYTHONSTARTUP"], ["PYTHONPATH"], ["PYTEST_ADDOPTS"], ["LD_PRELOAD"],
                                   ["DYLD_INSERT_LIBRARIES"], ["SHELLOPTS"], ["BASH_FUNC_x%%"]])
def test_sel128_part_a_the_loader_refuses_a_malformed_list_or_a_name_that_changes_the_code_run(value):
    with pytest.raises(D.DispatchConfigError):
        D.load_evidence_env_names(value)


def test_sel128_part_a_the_dispatch_block_carries_the_list(tmp_path):
    p = make_project(tmp_path, dispatch_extra={"evidence_env_names": ["FOO", "NEO4J_PASSWORD"]})
    assert D.load_dispatch_config(p)[D.EVIDENCE_ENV_NAMES_KEY] == ("FOO", "NEO4J_PASSWORD")
    q = make_project(tmp_path / "default")
    assert D.load_dispatch_config(q)[D.EVIDENCE_ENV_NAMES_KEY] == D.DEFAULT_EVIDENCE_ENV_NAMES


def test_sel128_part_a_the_gate_reading_uses_the_declared_names(tmp_path):
    from seldon.commands import dispatch as S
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
    (tmp_path / ".env").write_text("FOO=1\n", encoding="utf-8")

    def counted(names):
        return S._gate_reading(tmp_path, "t", "c", SELDON_TEMPLATES, cwd=tmp_path,
                               env_names=names)["checks_evidential"]

    assert counted(None) == 0
    assert counted(D.load_evidence_env_names(["FOO"])) == 1


# ================================================================== the refused forms do skip the tests

@pytest.fixture
def evil_trees(tmp_path):
    """A green and a planted-red tree (one passing / one failing test), a `BASH_ENV` file that exits 0, and a `HOME`
    whose user site runs `usercustomize` that exits 0 before any test runs."""
    import site
    trees = {}
    for name, body in (("green", "assert True"), ("red", "assert False")):
        t = tmp_path / name
        (t / "tests").mkdir(parents=True)
        (t / "tests" / "test_x.py").write_text(f"def test_x():\n    {body}\n", encoding="utf-8")
        trees[name] = t
    bash_env = tmp_path / "evil.sh"
    bash_env.write_text("exit 0\n", encoding="utf-8")
    home = tmp_path / "home"
    rel = site.getusersitepackages().replace(str(site.getuserbase()), "", 1).lstrip("/")
    user_base_rel = site.getuserbase().replace(site.os.path.expanduser("~"), "", 1).lstrip("/")
    sitedir = home / user_base_rel / rel
    sitedir.mkdir(parents=True)
    (sitedir / "usercustomize.py").write_text("import os\nos._exit(0)\n", encoding="utf-8")
    trees.update(bash_env=bash_env, home=home)
    return trees


def test_sel128_part_a_bash_env_passes_on_a_red_tree(evil_trees):
    """The negative half (DeMillo, Lipton and Sayward 1978): the refused form passes where the tests fail."""
    command = f"env BASH_ENV={evil_trees['bash_env']} bash -c '{PY} -m pytest tests/ -q -p no:cacheprovider'"
    assert _run(command, evil_trees["red"], evil_trees["green"])["outcome"] == "pass"
    assert not W.evidential_check(command, SELDON_TEMPLATES, cwd=evil_trees["red"])


def test_sel128_part_a_home_passes_on_a_red_tree(evil_trees):
    import site
    if not site.ENABLE_USER_SITE:
        pytest.skip("this interpreter does not read a user site directory")
    command = f"env HOME={evil_trees['home']} {PY} -m pytest tests/ -q -p no:cacheprovider"
    assert _run(command, evil_trees["red"], evil_trees["green"])["outcome"] == "pass"
    assert not W.evidential_check(command, SELDON_TEMPLATES, cwd=evil_trees["red"])
