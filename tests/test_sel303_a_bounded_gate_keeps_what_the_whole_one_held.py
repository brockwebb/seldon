"""SEL-303 (AD-034 ADDENDUM 55): what the whole suite held without saying so, a bounded gate holds too.

`cc_tasks/2026-12-25_SEL-303_a_bounded_gate_keeps_what_the_whole_one_held_when_its_command_its_plan_or_its_table_is_short.md`.
AD-034 ADDENDUM 51 replaced the whole suite before a merge with a chosen part of it. REVIEW-019 (F-02 to F-06) found five
places that still assumed the whole. Its red tests are the ones named `test_f0N_...` here; the others are SEL-303's.

No Neo4j: every repository is a temporary checkout, the fixture of ADDENDUM 51's own tests (eight test files of 100
seconds each and a budget of 250, which holds two).
"""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from seldon.commands import dispatch as dispatch_cmd
from seldon.commands import dispatch_worktree as W
from seldon.core import gate_plan as GP
from tests.test_no_merge_gate_falls_back_to_the_whole_suite import (  # noqa: F401  (repo is a fixture)
    CODE, FILES, NOW, SUITE, T0, TESTS, UNITS, commit, config, edit, gate_event, git, plan, repo, table)

FULL_HEADER = "# t\n\n**Gate:** full\n"


# ===================================================== F-02: an option that only means something for the whole suite

@pytest.mark.parametrize("option", ["--ignore=tests/live", "--ignore-glob=tests/live*", "--deselect=tests/test_a.py::test_x",
                                    "--cov=pkg --cov-fail-under=80"])
def test_f02_an_option_that_only_means_something_for_the_whole_suite_is_not_carried_to_a_part_of_it(option):
    """pytest runs an ignored file that is named, and a coverage floor fails a part of the suite that passes."""
    cfg = GP.load_gate_config(None, f"pytest tests/ -q {option}")
    assert not GP.declared(cfg) and cfg["unbounded"]


@pytest.mark.parametrize("name", ["--ignore", "--ignore-glob", "--deselect", "--cov-fail-under", "--lf", "--last-failed",
                                  "--ff", "--failed-first", "--nf", "--new-first", "--sw", "--stepwise", "--sw-skip",
                                  "--stepwise-skip"])
def test_every_such_option_is_named_in_unbounded_however_it_is_written(name):
    for form in ("pytest tests/ -q {}=v", "pytest tests/ -q {} v", "pytest -q {} tests/", "pytest tests/ '{}=v w'",
                 "PYTEST_ADDOPTS='-q {}=v' pytest tests/", "pytest tests/ -o 'addopts={} v'"):
        cfg = GP.load_gate_config(None, form.format(name))
        assert not GP.declared(cfg) and f"`{name}`" in cfg["unbounded"], (form, cfg["unbounded"])


@pytest.mark.parametrize("command", ["pytest tests/ --cov=pkg --cov-report=xml", "pytest tests/ --maxfail=2",
                                     "pytest tests/ -k 'not ignore'", "pytest tests/ --junitxml=out/a--ff.xml"])
def test_an_option_that_means_the_same_for_one_file_is_kept(command):
    cfg = GP.load_gate_config(None, command)
    assert GP.declared(cfg) and cfg["test_command"] == command.replace("tests/", "{tests}")


def test_a_test_command_the_project_declares_is_its_own_statement():
    cfg = GP.load_gate_config({"test_command": "pytest {tests} --deselect=tests/test_a.py::test_x"},
                              "pytest tests/ --deselect=tests/test_a.py::test_x")
    assert GP.declared(cfg) and cfg["unbounded"] is None


# ===================================================================================== F-03: a plan that is not made

def _red(**over) -> dict:
    return gate_event(NOW - timedelta(days=3), "red", **{"outcome": "fail", "failed_files": [TESTS[6]], **over})


def _unplanned(r: Path, red: dict, **kw) -> dict:
    return GP.unplanned(r, "main", "git said no", "feat", gcfg=config(), events=[red, gate_event()], now=NOW, **kw)


def test_f03_a_plan_that_could_not_be_made_still_runs_what_main_failed(repo):  # noqa: F811
    red = _red()
    for asked in ({"task_text": FULL_HEADER}, {"full": True}):
        p = _unplanned(repo, red, closure=red, **asked)
        assert p["tier"] == GP.TIER_FULL and p["reason"].startswith("requested: "), "the whole suite was asked for"
        assert p["owed"] == [] and p["files_selected"] == p["files_total"] == len(TESTS)
    p = _unplanned(repo, red, closure=red)
    assert p["tier"] == GP.TIER_SCOPED and TESTS[6] in p["tests"]
    assert p["always"]["main_red"] == [TESTS[6]]
    assert p["main_red"]["event_id"] == "red" and p["main_red"]["applied"] == "failed_files"


def test_a_plan_that_could_not_be_made_under_a_red_main_that_named_no_file_says_both_causes(repo):  # noqa: F811
    red = _red(outcome="timeout", failed_files=[])
    p = _unplanned(repo, red, closure=red)
    assert [x.split(":")[0] for x in p["owed"]][:2] == ["plan_failed", "main_red"]
    assert p["main_red"]["applied"] == "bounded" and p["tests"]


@pytest.mark.parametrize("text, tier", [(FULL_HEADER, "full"), ("# t\n", "scoped")])
def test_the_merge_gate_hands_its_fallback_the_header_and_the_red_run(repo, monkeypatch, text, tier):  # noqa: F811
    """`dispatch_worktree._gate` itself, where git refuses the plan."""
    def refused(*a, **k):
        raise GP.GateConfigError("git said no")
    monkeypatch.setattr(GP, "plan", refused)
    (repo / "task.md").write_text(text, encoding="utf-8")
    cfg = {"gate_command": "true", "gate_timeout_s": 60, "log_dir": "logs",
           "gate": {**config(), "test_command": "true {tests}"}}
    out = W._gate(repo, cfg, repo, "t", call_site="merge_gate", base="main", branch="feat", task_rel="task.md",
                  closure=_red())
    assert out["ok"] and out["tier"] == tier
    assert (out.get("main_red") or {}).get("event_id") == (None if tier == "full" else "red")


# ==================================================================== F-04: what is known of a file whose row was refused

def _refuse(r: Path, out: list, held: dict | None = None, units: dict | None = None) -> None:
    """main's table with the rows of `out` refused and `held` its `held_reach`; main is left checked out."""
    git(r, "checkout", "-q", "main")
    table(r, git(r, "rev-parse", "HEAD~1"), units={t: u for t, u in (units or UNITS).items() if t not in out},
          refused_rows={t: "timeout after 60 s" for t in out}, held_reach=held)
    commit(r, "table", T0 + 90)


def _alpha(n: int) -> dict:
    return {"pkg/mod.py": FILES["pkg/mod.py"].replace("return 1", f"return 1{n}")}


def _eight_plans(r: Path, files=_alpha):
    """The plans of eight changes: the order inside a class is shuffled by the change set."""
    for n in range(8):
        git(r, "checkout", "-q", "-B", f"feat{n}", "main")
        edit(r, files(n))
        p = GP.plan(r, config(), base="main", gate_command=SUITE, branch=f"feat{n}", now=NOW, events=[gate_event()])
        assert p["tier"] == GP.TIER_SCOPED and len(p["tests"]) == 2, p
        yield p


def test_f04_a_refused_file_known_to_reach_the_change_is_not_dropped_for_ones_that_do_not(repo):  # noqa: F811
    """test_a reaches `alpha` and its row was refused with five others; the budget holds two files."""
    _refuse(repo, [TESTS[0], *TESTS[3:]], {TESTS[0]: UNITS[TESTS[0]]["reach"]})
    for p in _eight_plans(repo):
        assert TESTS[0] in p["tests"], "the one file known to reach the change was left out"
        assert "held_reach" in p["reach"]["paths"]["pkg/mod.py"]["by"]
        assert p["always"]["refused_unconnected"] == TESTS[3:]
        assert any(x.startswith("budget: 4 file(s)") for x in p["owed"]), "the refused files left out are still owed"


def test_refused_files_do_not_crowd_out_the_files_the_table_selected(repo):  # noqa: F811
    """test_a and test_b are in the table and reach `alpha`; the other six were refused and nothing connects them."""
    _refuse(repo, TESTS[2:], {TESTS[2]: {"pkg/mod.py": ["<module>", "beta"]}}, {**UNITS, TESTS[1]: UNITS[TESTS[0]]})
    for p in _eight_plans(repo):
        assert p["tests"] == TESTS[:2]


def test_a_refused_file_comes_before_the_rest_of_the_suite_and_after_a_new_one(repo):  # noqa: F811
    """`hook/run.sh` makes every file a candidate and selects none: test_h is new to the table, test_c was refused."""
    _refuse(repo, [TESTS[2]], units={t: u for t, u in UNITS.items() if t != TESTS[7]})
    for p in _eight_plans(repo, lambda n: {"hook/run.sh": f"echo {n}\n"}):
        assert p["tests"] == [TESTS[2], TESTS[7]]
    git(repo, "checkout", "-q", "-B", "feat", "main")
    edit(repo, {"hook/run.sh": "false\n"})
    cfg = config()
    cfg["budget"]["seconds"] = 100
    assert plan(repo, cfg)["tests"] == [TESTS[7]]


def test_a_held_pair_the_change_does_not_touch_selects_nothing(repo):  # noqa: F811
    _refuse(repo, [TESTS[1]], {TESTS[1]: {"pkg/mod.py": ["<module>", "beta"]}})
    git(repo, "checkout", "-q", "-B", "feat")
    edit(repo, CODE)
    p = plan(repo)
    assert p["always"]["refused_unconnected"] == [TESTS[1]]
    assert p["reach"]["paths"]["pkg/mod.py"]["by"] == ["functions"]


# ========================================================================= F-05: a budget that declares part of itself

def test_f05_a_budget_that_changes_one_value_keeps_the_defaults_of_the_rest():
    cfg = GP.load_gate_config({"budget": {"seconds": 500}}, SUITE)
    assert cfg["budget"] == {**GP.load_gate_config(None, SUITE)["budget"], "seconds": 500}
    assert GP.DEFAULTS["budget"]["seconds"] == 250, "the defaults are not written to"


@pytest.mark.parametrize("budget, said", [({"secnds": 500}, "secnds"), ({"seconds": None}, "seconds"), ([500], "mapping")])
def test_a_budget_with_an_unknown_key_or_a_bad_value_is_still_refused(budget, said):
    with pytest.raises(GP.GateConfigError, match=said):
        GP.load_gate_config({"budget": budget}, SUITE)


# ============================================================================================ F-06: the status's reason

def test_f06_the_status_says_why_a_gate_is_not_planned():
    age = GP.full_gate_age([], GP.load_gate_config(None, "make ci-local"))
    assert "not one pytest call" in str(age), age
    line = dispatch_cmd._full_gate_line(age)
    assert "not one pytest call" in line and "slices" not in line
    assert "the gate is not planned" in dispatch_cmd._full_gate_line(GP.full_gate_age([], None))
