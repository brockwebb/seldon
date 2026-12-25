"""REVIEW-019: the tests that show F-02 to F-06, red on the reviewed code. Not collected by the suite (it runs `tests/`).

SEL-303 moves each into its own test file and turns it green. Run from the repository's root:
`PYTHONPATH=. python -m pytest <this file> -q -p no:cacheprovider`.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from seldon.core import gate_plan as GP
from tests.test_no_merge_gate_falls_back_to_the_whole_suite import (  # noqa: F401  (repo is a fixture)
    CODE, FILES, NOW, SUITE, TESTS, UNITS, commit, config, edit, gate_event, git, plan, repo, table, T0)


@pytest.mark.parametrize("option", ["--ignore=tests/live", "--ignore-glob=tests/live*", "--deselect=tests/test_a.py::test_x",
                                    "--cov=pkg --cov-fail-under=80"])
def test_f02_an_option_that_only_means_something_for_the_whole_suite_is_not_carried_to_a_part_of_it(option):
    """pytest runs an ignored file that is named, and a coverage floor fails a part of the suite that passes."""
    cfg = GP.load_gate_config(None, f"pytest tests/ -q {option}")
    assert not GP.declared(cfg) and cfg["unbounded"]


def test_f03_a_plan_that_could_not_be_made_still_runs_what_main_failed(repo):  # noqa: F811
    """The merge gate's own fallback: `_gate` holds `closure` and the header's text and passes neither."""
    import inspect
    red = gate_event(NOW - timedelta(days=3), "red", outcome="fail", failed_files=[TESTS[6]])
    takes = set(inspect.signature(GP.unplanned).parameters)
    kw = {k: v for k, v in {"closure": red, "task_text": "# t\n\n**Gate:** full\n"}.items() if k in takes}
    p = GP.unplanned(repo, "main", "git said no", "feat", gcfg=config(), events=[red, gate_event()], now=NOW, **kw)
    assert p["tier"] == GP.TIER_FULL, "the header asked for the whole suite"
    kw.pop("task_text", None)
    p = GP.unplanned(repo, "main", "git said no", "feat", gcfg=config(), events=[red, gate_event()], now=NOW, **kw)
    assert TESTS[6] in p["tests"] and p.get("main_red")


def test_f04_a_refused_file_known_to_reach_the_change_is_not_dropped_for_ones_that_do_not(repo):  # noqa: F811
    """test_a reaches `alpha` and its row was refused with five others; the budget holds two files."""
    git(repo, "checkout", "-q", "main")
    out = [TESTS[0], *TESTS[3:]]
    table(repo, git(repo, "rev-parse", "HEAD~1"), units={t: UNITS[t] for t in TESTS if t not in out},
          refused_rows={t: "timeout after 60 s" for t in out}, held_reach={TESTS[0]: UNITS[TESTS[0]]["reach"]})
    commit(repo, "table", T0 + 90)
    git(repo, "checkout", "-q", "-B", "feat")
    missed = []
    for n in range(8):                      # the order inside a class is shuffled by the change set
        git(repo, "checkout", "-q", "-B", f"feat{n}", "main")
        edit(repo, {"pkg/mod.py": FILES["pkg/mod.py"].replace("return 1", f"return 1{n}")})
        p = GP.plan(repo, config(), base="main", gate_command=SUITE, branch=f"feat{n}", now=NOW, events=[gate_event()])
        assert p["tier"] == GP.TIER_SCOPED and len(p["tests"]) == 2, p
        if TESTS[0] not in p["tests"]:
            missed.append(n)
    assert missed == [], "the one file known to reach the change was left out"


def test_f05_a_budget_that_changes_one_value_keeps_the_defaults_of_the_rest():
    cfg = GP.load_gate_config({"budget": {"seconds": 500}}, SUITE)
    assert cfg["budget"] == {**GP.load_gate_config(None, SUITE)["budget"], "seconds": 500}


def test_f06_the_status_says_why_a_gate_is_not_planned():
    age = GP.full_gate_age([], GP.load_gate_config(None, "make ci-local"))
    assert "not one pytest call" in str(age), age
