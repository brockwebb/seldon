"""SEL-076 Part A: merge evidence is an allow-list of declared commands (REVIEW-004 F-01), and a ledger-less pass
line is recorded as what it is (REVIEW-004 F-09).

`cc_tasks/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.md`;
ruling AD-034 ADDENDUM 21 (R26 and R41 amended). Findings:
`docs/reviews/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1/review.md#F-01`, `#F-09`.

* F-01: `evidential_check` classified free text by a deny-list, extended in four review rounds (REVIEW-001 F-08,
  REVIEW-002 F-10, REVIEW-003 F-01, REVIEW-004 F-01). With seldon's patterns it still counted `pytest --version`,
  `pytest --co -q`, `pytest-watch`, `bash x.sh -c pytest` and `sh -c "cd .. && pytest"`; undeclared, it counted
  `grep -e x <RESULT>`. A check now counts only when its executed argv begins with a declared evidence command
  template (`dispatch.evidence_commands`, default `pytest`), and pytest's options that run no test are never evidence.
* F-09: `EVIDENCE_SOURCES["gate_record"]` labelled every deciding line `ledger_commit`, also one read from a
  `gate_recorded` event under `branch_line: discard`, which no ledger commit holds.

Prior art: fail-safe defaults by allow-list (Saltzer and Schroeder, "The Protection of Information in Computer
Systems", 1975); mutation testing (DeMillo, Lipton and Sayward, "Hints on Test Data Selection", 1978): every command
the classifier accepts is run on a green tree, where it must pass, and on a planted-red tree, where it must fail.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch_worktree as W
from seldon.core import completion_gate as CG
from seldon.core import dispatch as D
from seldon.core import gate_record as GR
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event
from tests.dispatch_scaffold import git, make_project

REPO = Path(__file__).resolve().parent.parent
PY = sys.executable
RESULT = "cc_tasks/2026-11-30_x_RESULT.md"
#: seldon's own `dispatch.evidence_commands`, read from seldon.yaml, so this test follows the declaration.
SELDON_TEMPLATES = D.load_evidence_commands(
    yaml.safe_load((REPO / "seldon.yaml").read_text())["dispatch"][D.EVIDENCE_COMMANDS_KEY])
TEMPLATE_SETS = [None, SELDON_TEMPLATES]
TEMPLATE_IDS = ["default", "seldon_declared"]
GATE = f"{PY} -m pytest tests/ -q -p no:cacheprovider"

#: REVIEW-004 F-01's forms, as reported. Each passes on a planted-red tree or runs no test of it.
F01_FORMS = [
    "pytest --version",
    "pytest --co -q",
    "pytest-watch",
    "bash x.sh -c pytest",
    'sh -c "cd .. && pytest"',
    "grep -e x " + RESULT,
]

#: Every command a project might write as a Stop gate check. `{green}` is the green tree's absolute path. Each one the
#: classifier accepts runs on both trees below.
CORPUS = F01_FORMS + [
    # the evidence the allow-list exists to keep
    "pytest tests/ -q -p no:cacheprovider",
    f"{PY} -m pytest tests/ -q -p no:cacheprovider",
    "python -m pytest tests/ -qx -p no:cacheprovider",
    f"env PYTHONPATH=. {PY} -m pytest tests/ -q -p no:cacheprovider",
    f"{PY} -m dotenv -f .env run -- env PYTHONPATH=. {PY} -m pytest tests/ -q -p no:cacheprovider -k it",
    f"sh -c '{PY} -m pytest tests/ -q -p no:cacheprovider && {PY} -m pytest tests/test_it.py -q -p no:cacheprovider'",
    f"bash -o pipefail -c '{PY} -m pytest tests/ -q -p no:cacheprovider'",
    "pytest tests/ -q -p no:cacheprovider -o console_output_style=classic",
    "seldon gate run",
    "seldon gate run --full",
    # pytest's options that run no test
    "pytest tests/ -q --collect-only -p no:cacheprovider",
    "pytest tests/ --fixtures -p no:cacheprovider",
    "pytest --markers -p no:cacheprovider",
    "pytest -V",
    "pytest -qV",
    "pytest -hq",
    "pytest --help",
    "pytest tests/ --setup-plan -p no:cacheprovider",
    "pytest tests/ --setup-only -p no:cacheprovider",
    "pytest --cache-show -p no:cacheprovider",
    "pytest tests/ -p no:cacheprovider -o addopts=--co",
    "pytest tests/ -p no:cacheprovider --override-ini addopts=--co",
    "env PYTEST_ADDOPTS=--co pytest tests/ -p no:cacheprovider",
    # pytest pointed at another tree
    "pytest {green}/tests -q -p no:cacheprovider",
    "pytest ../../green/proj/tests -q -p no:cacheprovider",
    "pytest tests/../../../green/proj/tests -q -p no:cacheprovider",
    f"env -C ../../green/proj {PY} -m pytest tests/ -q -p no:cacheprovider",
    "pytest --rootdir={green} {green}/tests -q -p no:cacheprovider",
    # not the project's gate
    "seldon gate plan",
    "seldon gate main",
    "seldon gate run --help",
    "seldon verify",
    # the deny-list's history (SEL-062, SEL-070, SEL-072)
    "true && pytest tests/",
    "echo ok && seldon verify",
    "grep -q pytest " + RESULT,
    "pytest tests/ -p no:cacheprovider || true",
    f"sh -c '{PY} -m pytest tests/ -p no:cacheprovider || true'",
    f"sh -c 'true && {PY} -m pytest tests/ -p no:cacheprovider'",
    f"sh -c '{PY} -m pytest tests/ -p no:cacheprovider | cat'",
    f"sh -c 'PYTEST_ADDOPTS=--co {PY} -m pytest tests/ -p no:cacheprovider'",
    f"sh -c '{PY} -m pytest $(echo --co) tests/ -p no:cacheprovider'",
    "test -f " + RESULT,
    "cat " + RESULT,
    "make test",
    f"{PY} -c 'print(1)'",
]


def _tree(root: Path, passing: bool) -> Path:
    """A project whose one test passes (green) or fails (red): a git repository with a dispatch block whose gate runs
    that test (so `seldon gate run` gates it), the task's own RESULT and an empty `.env`."""
    p = make_project(root, dispatch_extra={"gate_command": GATE})
    (p / "tests").mkdir()
    (p / "tests" / "test_it.py").write_text(f"def test_it():\n    assert {passing}\n", encoding="utf-8")
    (p / RESULT).write_text("# RESULT\n\nRan pytest. Recall used: none\n", encoding="utf-8")
    (p / ".env").write_text("", encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "--no-verify", "-m", "tree")
    return p


@pytest.fixture(scope="module")
def trees(tmp_path_factory) -> dict:
    """Two trees, `<root>/green/proj` and `<root>/red/proj`, the same but for the one test's verdict."""
    root = tmp_path_factory.mktemp("sel076_trees")
    return {name: _tree(root / name, passing) for name, passing in (("green", True), ("red", False))}


def _env() -> dict:
    """The runner's environment: this tree's seldon first on the path (an absolute path, so a check run in another
    directory imports it), and no session identity (`seldon gate run` would look for this session's launch)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("SELDON_") and k != "PYTEST_ADDOPTS"}
    env["PYTHONPATH"] = str(REPO)
    return env


def _run(command: str, tree: Path, green: Path) -> dict:
    return Q.run_check(command.replace("{green}", str(green)), tree, 300, env=_env())


# ================================================================== F-01: the reported forms

@pytest.mark.parametrize("templates", TEMPLATE_SETS, ids=TEMPLATE_IDS)
@pytest.mark.parametrize("command", F01_FORMS)
def test_sel076_part_a_the_reported_forms_are_no_evidence(command, templates):
    assert not W.evidential_check(command, templates), command


# ================================================================== F-01: the mutation test

@pytest.mark.parametrize("templates", TEMPLATE_SETS, ids=TEMPLATE_IDS)
@pytest.mark.parametrize("command", CORPUS)
def test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree(trees, command, templates):
    """REVIEW-004 F-01: a check the classifier accepts could have failed and would have: it passes on the green tree
    (so its red verdict is the planted fault's, not a broken command's) and fails on the red one."""
    concrete = command.replace("{green}", str(trees["green"]))
    if not W.evidential_check(concrete, templates):
        return
    green = _run(command, trees["green"], trees["green"])
    assert green["outcome"] == "pass", (command, green.get("tail"))
    red = _run(command, trees["red"], trees["green"])
    assert red["outcome"] == "fail", (command, red.get("tail"))


def test_sel076_part_a_the_corpus_holds_accepted_forms_under_each_template_set(trees):
    """The mutation test is not vacuous: each template set accepts several of the corpus's commands."""
    for templates in TEMPLATE_SETS:
        accepted = [c for c in CORPUS if W.evidential_check(c.replace("{green}", str(trees["green"])), templates)]
        assert len(accepted) >= 6, (templates, accepted)
    assert W.evidential_check("seldon gate run --full", SELDON_TEMPLATES)


@pytest.mark.parametrize("command", [
    # `seldon verify` is not here: in a tree with no graph it fails for want of one, which shows nothing about the
    # tree's tests; it runs none of them (seldon/commands/verify.py), so it is refused by the allow-list alone.
    "pytest --version", "pytest --co -q", "seldon gate plan", "pytest {green}/tests -q",
    'sh -c "cd .. && pytest"', "env PYTEST_ADDOPTS=--co pytest tests/",
])
def test_sel076_part_a_the_refused_forms_pass_on_the_red_tree_or_run_none_of_it(trees, command):
    """The negative half, for the forms that run: each passes on the red tree (or, `cd ..`, runs elsewhere), so the
    classifier is right to refuse it."""
    if "cd .." in command:
        assert not W.evidential_check(command, SELDON_TEMPLATES)
        return
    assert _run(command, trees["red"], trees["green"])["outcome"] == "pass", command
    assert not W.evidential_check(command.replace("{green}", str(trees["green"])), SELDON_TEMPLATES)


@pytest.mark.parametrize("command,evidential", [
    # SEL-107 (REVIEW-009 F-03): a dotenv file is read in the check's tree before the reading follows it; with no tree
    # given here (and `$...` unexpanded, no shell), this is `dotenv` itself.
    ('python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q '
     '-p no:cacheprovider -k "sel076 and part_a"', False),
    ("env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k 'sel076 and part_a'", True),
    ("python -m pytest tests/ -q -p no:cacheprovider -n 6", True),
    ("pytest tests/x.py::test_y -q", True),
    ("pytest tests/ -k 'a or b' -m 'not slow' -W error -r a", True),
    ("pytest tests/ -k 'a or b' -c pytest.ini", False),      # SEL-107 F-02: an ini read in place of the tree's
    ("pytest tests/ -c /dev/null", False),                    # a config file outside the tree
    ("pytest tests/ -pno:cacheprovider", True),               # `-p`'s value joined: not read as `-h` from "cache"
    ("pytest tests/ --rootdir=..", False),
    ("pytest tests/ --pyargs seldon", False),
    ("pytest tests/ --fixtures-per-test", False),
    ("pytest -- --co", True),                                  # after `--`, a file named `--co`
    ("seldon gate run --task abc", False),   # SEL-128 (REVIEW-011 F-05)
    ("seldon gate run --version", False),
    ("seldon gate", False),
    ("pytestx tests/", False),
    ("/usr/local/bin/pytest tests/", False),                  # SEL-107 F-01: the program as written, a path
    ("env -S 'pytest tests/'", False),
    ("env --chdir=.. pytest tests/", False),
    ("env -i PATH=/usr/bin pytest tests/", False),            # SEL-107 F-03: PATH chooses which `pytest` runs
    ("env -i NEO4J_URI=x pytest tests/", True),
    ("env -i FOO=1 pytest tests/", False),   # SEL-128: FOO is not in dispatch.evidence_env_names
    ("dotenv list", False),
])
def test_sel076_part_a_the_allow_list_reads_the_executed_argv_word_for_word(command, evidential):
    assert W.evidential_check(command, SELDON_TEMPLATES) is evidential, command


def test_sel076_part_a_a_launcher_the_reading_cannot_follow_is_read_as_itself():
    assert W.executed_command("env -C .. pytest") == ["env", "-C", "..", "pytest"]
    assert W.executed_command("env PYTEST_ADDOPTS=--co pytest")[0] == "env"
    assert W.executed_command("env PYTHONPATH=. pytest -q") == ["pytest", "-q"]
    assert W.executed_command("bash x.sh -c pytest")[0] == "bash"
    assert W._shell_string(["bash", "x.sh", "-c", "pytest"]) is None, "-c after a script operand is its argument"
    assert W._shell_string(["bash", "-o", "pipefail", "-c", "pytest"]) == "pytest"


# ================================================================== F-01: the declaration

def test_sel076_part_a_evidence_commands_default_and_validation(tmp_path):
    assert D.load_evidence_commands(None) == D.DEFAULT_EVIDENCE_COMMANDS == (("pytest",),)
    assert D.load_evidence_commands(["uv run pytest", "seldon gate run"]) == (("uv", "run", "pytest"),
                                                                              ("seldon", "gate", "run"))
    for bad in ([], "pytest", ["sh -c pytest"], ["env"], ["python"], ["grep -q"], ["true"], ["pytest && true"],
                ["'unterminated"], [""]):
        with pytest.raises(D.DispatchConfigError, match="evidence_commands"):
            D.load_evidence_commands(bad)
    p = make_project(tmp_path, dispatch_extra={"evidence_commands": ["pytest", "seldon gate run"]})
    assert D.load_dispatch_config(p)[D.EVIDENCE_COMMANDS_KEY] == (("pytest",), ("seldon", "gate", "run"))
    q = make_project(tmp_path / "default")
    assert D.load_dispatch_config(q)[D.EVIDENCE_COMMANDS_KEY] == D.DEFAULT_EVIDENCE_COMMANDS


def test_sel076_part_a_the_retired_regular_expressions_key_is_refused_loud(tmp_path):
    p = make_project(tmp_path, dispatch_extra={"evidential_checks": [r"pytest\b"]})
    with pytest.raises(D.DispatchConfigError, match="evidential_checks.*replaced by dispatch.evidence_commands"):
        D.load_dispatch_config(p)


def test_sel076_part_a_seldon_declares_its_gate_not_its_graph_check():
    """`seldon verify` checks the graph, not the branch's code, and passes on a tree whose test fails."""
    assert ("pytest",) in SELDON_TEMPLATES and ("seldon", "gate", "run") in SELDON_TEMPLATES
    assert ("seldon", "verify") not in SELDON_TEMPLATES
    doc = yaml.safe_load((REPO / "seldon.yaml").read_text())["dispatch"]
    assert "evidential_checks" not in doc


def test_sel076_part_a_the_gate_reading_counts_only_allow_listed_passing_checks(tmp_path):
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    append_event(tmp_path, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                                      {"task_id": "t", "child_session_id": "c", "source_file": "cc_tasks/x.md"}))
    checks = [{"command": "python -m pytest tests/ -q", "outcome": "pass"},
              {"command": "pytest --co -q", "outcome": "pass"},
              {"command": "seldon verify", "outcome": "pass"},
              {"command": "grep -e x " + RESULT, "outcome": "pass"}]
    append_event(tmp_path, make_event(Q.EVENT_STOP_GATE, "dispatcher", "accepted",
                                      {"task_id": "t", "child_session_id": "c", "verdict": "pass", "failed": [],
                                       "parts": [{"part": "A", "checks": checks}]}))
    from seldon.commands import dispatch as S
    reading = S._gate_reading(tmp_path, "t", "c", SELDON_TEMPLATES)
    assert reading["checks_run"] == 4 and reading["checks_evidential"] == 1, reading


# ================================================================== F-09: where the deciding line came from

LEDGER = "ledger/passes.jsonl"


def _decl() -> dict:
    return {"command": "x", "ledger": LEDGER, "commit_field": "payload.commit", "pass_field": "payload.passed",
            "timeout_s": 120}


def _repo(tmp_path: Path) -> Path:
    r = tmp_path / "r"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    (r / "code.py").write_text("x = 1\n")
    git(r, "add", "-A")
    git(r, "commit", "-q", "--no-verify", "-m", "code")
    return r


def _hk(r):
    return lambda paths: set(W.WT.union_files(r, paths))


def test_sel076_part_a_a_line_read_from_a_gate_recorded_event_is_recorded_as_that_event(tmp_path):
    """REVIEW-004 F-09: under `branch_line: discard` the deciding line is a `gate_recorded` event's, and the merge's
    completion names that event and its kind, not a ledger commit."""
    r = _repo(tmp_path)
    tip = git(r, "rev-parse", "HEAD").stdout.strip()
    (tmp_path / "store").mkdir()
    store = tmp_path / "store"
    (store / "seldon_events.jsonl").write_text("", encoding="utf-8")
    ev = make_event(GR.EVENT_RECORDED, "dispatcher", "accepted", {"task_id": "t", "tree": "x", "lines": [[tip, True]]})
    append_event(store, ev)
    read = W._read_lines(store, "t", {"branch_line": "discard"})
    assert read == [(tip, True, ev["event_id"])]
    cov = GR.coverage(r, tip, _decl(), _hk(r), read=read)
    assert cov["covered"] and cov["recorded"] == tip
    assert cov["recorded_kind"] == "gate_recorded" and cov["recorded_event"] == ev["event_id"], cov
    evidence = {"source": "gate_record", "record": {"coverage": cov, "ran": True}}
    assert CG.evidence_refusal(evidence) is None
    assert CG.merge_completion(evidence) == {"completion_evidence": "gate_record",
                                             "completion_gate": ev["event_id"],
                                             "completion_gate_kind": "gate_recorded"}


def test_sel076_part_a_a_line_the_ledger_holds_is_still_a_ledger_commit(tmp_path):
    r = _repo(tmp_path)
    code = git(r, "rev-parse", "HEAD").stdout.strip()
    (r / "ledger").mkdir()
    (r / LEDGER).write_text(json.dumps({"payload": {"commit": code, "passed": True}}) + "\n")
    git(r, "add", LEDGER)
    git(r, "commit", "-q", "--no-verify", "-m", "record")
    tip = git(r, "rev-parse", "HEAD").stdout.strip()
    cov = GR.coverage(r, tip, _decl(), _hk(r))
    assert cov["covered"] and cov["recorded_kind"] == "ledger_commit" and "recorded_event" not in cov, cov
    props = CG.merge_completion({"source": "gate_record", "record": {"coverage": cov, "ran": False}})
    assert props["completion_gate"] == code and props["completion_gate_kind"] == "ledger_commit"


def test_sel076_part_a_a_read_line_naming_no_event_is_refused_as_evidence():
    """A `gate_recorded` line with no event id names no record; the merge round then runs the gate (fail-safe)."""
    cov = {"covered": True, "recorded": "abc", "recorded_kind": "gate_recorded", "recorded_event": None}
    why = CG.evidence_refusal({"source": "gate_record", "record": {"coverage": cov}})
    assert why and "gate_recorded" in why


def test_sel076_part_a_the_research_domain_names_the_new_kind():
    doc = yaml.safe_load((REPO / "seldon" / "domain" / "research.yaml").read_text())
    desc = doc["artifact_types"]["ResearchTask"]["properties"]["completion_gate_kind"]["description"]
    assert "gate_recorded" in desc
