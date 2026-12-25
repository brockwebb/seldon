"""SEL-293 (AD-034 ADDENDUM 51): no merge gate falls back to the whole suite.

`cc_tasks/2026-12-24_SEL-293_no_merge_gate_falls_back_to_the_whole_suite_what_the_planner_cannot_judge_runs_a_bounded_set.md`.
From 2026-12-06 to 12-24, 263 merge gates ran the whole suite, 108.6 hours, because AD-034-R32 made a gate whole
whenever the planner could not judge a change. `docs/evidence/bounded_gate/paths.md` lists the ways; each has a case
here that was whole before (`docs/evidence/bounded_gate/red.txt`).

No Neo4j: every repository is a temporary git checkout. The suite is eight test files of 100 seconds each, so a budget
of 250 holds two and the whole suite does not fit.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_worktree as W
from seldon.core import adopt as AD
from seldon.core import dispatch as D
from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from tests.test_sel010r2_ooda_gate_and_adopt import PROJECT_YAML, adoptee, kit  # noqa: F401  (fixtures)

DAY = 86400
T0 = 1_780_000_000
NOW = datetime(2026, 12, 24, 12, tzinfo=timezone.utc)
SUITE = "python -m pytest tests/ -q"
SCOPED = "python -m pytest {tests} -q"
TABLE = "reach/table.json.gz"
MOD = "def alpha():\n    return 1\n\n\ndef beta():\n    return 2\n"
TESTS = [f"tests/test_{c}.py" for c in "abcdefgh"]
FILES = {"pkg/__init__.py": "", "pkg/mod.py": MOD, "docs/guide.md": "# guide\n", "uv.lock": "1\n",
         "other/x.txt": "x\n", "hook/run.sh": "true\n", "tests/conftest.py": "", ".gitignore": "logs/\n",
         "seldon.yaml": "dispatch:\n  gate_command: a\n",
         **{t: "def test_x():\n    assert True\n" for t in TESTS}}
#: test_a runs alpha, test_b runs beta; the rest reach nothing.
UNITS = {t: {"reach": {}, "seconds": 100.0} for t in TESTS}
UNITS[TESTS[0]] = {"reach": {"pkg/mod.py": ["<module>", "alpha"]}, "seconds": 100.0}
UNITS[TESTS[1]] = {"reach": {"pkg/mod.py": ["<module>", "beta"]}, "seconds": 100.0}
DOCS = {"name": "documents", "paths": ["docs/**"], "tests": "none"}


def git(cwd: Path, *args: str, env: dict | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env={**os.environ, **(env or {})})
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def write(root: Path, files: dict) -> None:
    for rel, text in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")


def commit(root: Path, msg: str, when: int) -> str:
    git(root, "add", "-A")
    stamp = f"@{when} +0000"
    git(root, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", msg,
        env={"GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_DATE": stamp})
    return git(root, "rev-parse", "HEAD")


def table(root: Path, sha: str, **over) -> None:
    kw = {"recorder": GR.recorder_version(), "copies": {}, "units": UNITS, **over}
    GR.write_table(root / TABLE, commit=sha, code_roots=["pkg", "tests"], test_roots=["tests"], source="fixture", **kw)


@pytest.fixture
def repo(tmp_path) -> Path:
    """main with the suite and a trusted table; `feat` checked out."""
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    write(r, FILES)
    table(r, commit(r, "code", T0))
    commit(r, "table", T0 + 60)
    git(r, "checkout", "-q", "-b", "feat")
    return r


def config(**over) -> dict:
    block = {"slices": [DOCS], "test_command": SCOPED,
             "coverage_map": {"table": TABLE, "copies": {}, "forced": ["hook/**"], "source_readers": {},
                              "max_age_s": 2 * DAY},
             "budget": {"seconds": 250, "failure_window_s": DAY, "execution_window_s": 2 * DAY,
                        "recent_window_s": 7 * DAY, "min_points": 10}, **over}
    if block["coverage_map"] is None and "budget" not in over:
        del block["budget"]     # the packaged default is the same 250 seconds
    cfg = GP.load_gate_config({k: v for k, v in block.items() if v is not None}, SUITE)
    if "file_cost_s" not in over:
        cfg["file_cost_s"] = 100.0      # with no table and no whole run, every file costs what the table would say
    return cfg


def gate_event(at: datetime = NOW - timedelta(hours=3), eid: str = "g", **payload) -> dict:
    return {"event_type": GP.EVENT_GATE_RUN, "event_id": eid, "timestamp": at.isoformat(),
            "payload": {"tier": "full", "outcome": "pass", "tests_run": 8, "call_site": "scheduled",
                        "started_at": at.isoformat(), **payload}}


def plan(r: Path, cfg: dict | None = None, events: list | None = None, **kw) -> dict:
    return GP.plan(r, cfg or config(), base="main", gate_command=SUITE, branch="feat", now=NOW,
                   events=[gate_event()] if events is None else events, **kw)


def edit(r: Path, files: dict, when: int = T0 + 120) -> None:
    write(r, files)
    commit(r, "change", when)


CODE = {"pkg/mod.py": MOD.replace("return 1", "return 11")}


# ==================================================================== one case for each path of paths.md, rows 1 to 13

def _stale(r):
    edit(r, CODE)
    git(r, "checkout", "-q", "main")
    write(r, {"docs/later.md": "x\n"})
    commit(r, "main moves on", T0 + 3 * DAY)
    git(r, "checkout", "-q", "-B", "feat")
    edit(r, CODE, T0 + 3 * DAY + 60)


def _retable(**over):
    def make(r):
        git(r, "checkout", "-q", "main")
        table(r, git(r, "rev-parse", "main~1"), **over)
        commit(r, "another table", T0 + 90)
        git(r, "checkout", "-q", "-B", "feat")
        edit(r, CODE)
    return make


def _off_history(r):
    git(r, "checkout", "-q", "-b", "elsewhere", "main~1")
    write(r, {"docs/x.md": "x\n"})
    other = commit(r, "elsewhere", T0 + 30)
    git(r, "checkout", "-q", "main")
    table(r, other)
    commit(r, "a foreign table", T0 + 90)
    git(r, "checkout", "-q", "-B", "feat")
    edit(r, CODE)


def _unreadable(r):
    git(r, "checkout", "-q", "main")
    write(r, {TABLE: "not a table"})
    commit(r, "a broken table", T0 + 90)
    git(r, "checkout", "-q", "-B", "feat")
    edit(r, CODE)


def _conftest_imports_deleted(r):
    git(r, "checkout", "-q", "main")
    write(r, {"tests/conftest.py": "import test_h\n"})
    commit(r, "conftest", T0 + 90)
    git(r, "checkout", "-q", "-B", "feat")
    (r / "tests/test_h.py").unlink()
    commit(r, "delete", T0 + 120)


NOTHING = {"slices": None, "coverage_map": None, "test_command": None}
CASES = {
    "no_slices": (lambda r: edit(r, CODE), NOTHING, "no_slices"),
    "table_too_old": (_stale, {}, "coverage_map_stale: "),
    "table_off_history": (_off_history, {}, "coverage_map_stale: "),
    "table_of_another_recorder": (_retable(recorder="another"), {}, "coverage_map_stale: "),
    "table_with_other_copies": (_retable(copies={"a.py": "pkg/mod.py"}), {}, "coverage_map_stale: "),
    "table_missing": (lambda r: edit(r, CODE), {"coverage_map": {
        "table": "reach/absent.gz", "copies": {}, "forced": [], "source_readers": {}, "max_age_s": DAY}},
        "coverage_map_missing: "),
    "table_unreadable": (_unreadable, {}, "coverage_map_unreadable: "),
    "conftest": (lambda r: edit(r, {"tests/conftest.py": "X = 1\n"}), {}, "conftest: tests/conftest.py"),
    "conftest_imports_deleted": (_conftest_imports_deleted, {}, "conftest_imports_deleted: tests/conftest.py"),
    "full_path": (lambda r: edit(r, {"uv.lock": "2\n"}), {}, "full_path: uv.lock"),
    "coverage_forced": (lambda r: edit(r, {"hook/run.sh": "false\n"}), {}, "coverage_forced: hook/run.sh"),
    "new_top_level": (lambda r: edit(r, {"new/x.txt": "x\n"}), {}, "coverage_forced: new top-level entry new"),
    "unmatched": (lambda r: edit(r, {"other/x.txt": "y\n"}), {"coverage_map": None}, "unmatched: other/x.txt"),
    "slice_tests_missing": (lambda r: edit(r, {"other/x.txt": "y\n"}), {
        "slices": [{"name": "o", "paths": ["other/**"], "tests": ["tests/none_*.py"]}]}, "slice_tests_missing: o"),
    "gate_config_changed": (lambda r: edit(r, {"seldon.yaml": "dispatch:\n  gate_command: b\n"}), {},
                            "gate_config_changed: seldon.yaml"),
}


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_change_the_planner_cannot_judge_runs_a_bounded_set_and_says_what_is_owed(repo, case):
    make, over, cause = CASES[case]
    make(repo)
    p = plan(repo, config(**over))
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["reasons"] == [] and any(x.startswith(cause) for x in p["owed"]), p["owed"]
    assert p["reason"].startswith("bounded: ")
    assert 1 <= len(p["tests"]) <= 2, "at most 250 of the suite's 800 test-seconds"
    rec = GP.record_payload(p, {"outcome": "pass", "seconds": 1.0, "exit_code": 0}, call_site="merge_gate", events=[])
    assert rec["owed"] == p["owed"] and rec["tier"] == "scoped"


def test_a_red_main_that_named_no_file_bounds_the_plan(repo):
    edit(repo, CODE)
    red = gate_event(outcome="timeout", failed_files=[], commit="c" * 40)
    p = plan(repo, events=[red], closure=red)
    assert p["tier"] == GP.TIER_SCOPED and any(x.startswith("main_red: ") for x in p["owed"]), p
    assert p["main_red"]["applied"] == "bounded" and TESTS[0] in p["tests"] and len(p["tests"]) == 2


def test_a_plan_that_could_not_be_made_is_gated_on_a_bounded_set(repo):
    p = GP.unplanned(repo, "main", "git said no", "feat", gcfg=config(), events=[gate_event()], now=NOW)
    assert p["tier"] == GP.TIER_SCOPED and p["owed"][0] == "plan_failed: git said no"
    assert p["tests"] and len(p["tests"]) < len(TESTS)


# ============================================================================================ row 14 and 15: who may ask

@pytest.mark.parametrize("reason, full, own_checks_count", [
    ("requested: **Gate:** full", True, False),
    ("coverage_map_stale: t was recorded on x", False, False),
    ("plan_failed: git said no", False, False),
])
def test_only_a_tier_the_header_asked_for_is_owed_in_full(reason, full, own_checks_count):
    sg = {"gate": {"tier": "full", "reason": reason, "deferred": W.DEFERRED_TO_MERGE_ROUND}}
    assert W.deferred_full_tier(sg) is full
    finish = {"stop_gate": {"verdict": "pass", "checks_run": 2, "checks_evidential": 2, "event_id": "e"}}
    assert W.gate_evidence(finish, None, None, stop_gate_record=sg) is None, "a deferred gate did not run"
    bounded = {"ok": True, "tier": "scoped", "gate_run": "g"}
    got = W.gate_evidence(finish, bounded, None, stop_gate_record=sg)
    assert (got is None) is full, "the round's own bounded gate is evidence unless the header asked for the whole"


def test_the_header_still_asks_for_the_whole_suite(repo):
    edit(repo, CODE)
    p = plan(repo, task_text="# t\n\n**Gate:** full\n\n## x\n")
    assert p["tier"] == GP.TIER_FULL and p["reason"] == "requested: **Gate:** full" and p["owed"] == []


# ======================================================================== the choice: the table's, else Elbaum's

def test_a_stale_table_still_chooses_and_still_gives_the_costs(repo):
    _stale(repo)
    p = plan(repo)
    assert p["tests"] == [TESTS[0]], "alpha's reader, by the old table, and nothing else"
    assert p["budget"]["planned_s"] == 100.0


def test_without_a_table_the_costs_are_the_newest_whole_runs_and_a_recent_failure_goes_first(repo):
    edit(repo, CODE)
    order = repo / "logs" / "run.order.jsonl"
    order.parent.mkdir()
    order.write_text("".join(json.dumps({"nodeid": f"{t}::test_{i}", "duration": 40.0}) + "\n"
                             for t in TESTS for i in (1, 2)) + '{"nodeid": "cut sho', encoding="utf-8")
    whole = gate_event(per_test={"processes": [{"order": {"path": "logs/run.order.jsonl"}}]})
    failed = gate_event(NOW - timedelta(hours=1), "f", tier="scoped", outcome="fail", tests=[TESTS[6]],
                        failed_files=[TESTS[6]], call_site="merge_gate")
    p = plan(repo, config(**NOTHING), events=[whole, failed], primary=repo)
    assert p["budget"]["planned_s"] == 240.0 and len(p["tests"]) == 3, "three files of 80 s in 250"
    assert TESTS[6] in p["tests"]


def test_a_file_nothing_has_timed_costs_the_configured_seconds(repo):
    edit(repo, CODE)
    p = plan(repo, config(**NOTHING, file_cost_s=120))
    assert len(p["tests"]) == 2, "two files of 120 s in 250"


def test_a_plan_with_candidates_never_runs_nothing(repo):
    edit(repo, CODE)
    p = plan(repo, config(budget={"seconds": 10, "failure_window_s": DAY, "execution_window_s": 2 * DAY,
                                  "recent_window_s": 7 * DAY, "min_points": 10}))
    assert p["tests"] == [TESTS[0]], "one file, though it costs more than the budget (AD-034-R26)"


def test_a_tree_with_no_test_file_runs_the_gate_command_and_is_counted(repo):
    git(repo, "checkout", "-q", "main")
    for t in TESTS:
        (repo / t).unlink()
    commit(repo, "no tests", T0 + 90)
    git(repo, "checkout", "-q", "-B", "feat")
    edit(repo, CODE)
    p = plan(repo, config(**NOTHING))
    assert p["tier"] == GP.TIER_FULL and "no test file" in p["unbounded"]


# ============================================================================= the bound holds for the always-run set

def test_only_changed_and_failed_files_pass_the_budget_and_what_is_left_out_is_owed(repo):
    """Main's run is overdue, so every file counts as not run within We (row 18). Three test files changed."""
    edit(repo, {t: "def test_x():\n    assert 1\n" for t in TESTS[:3]})
    write(repo, CODE)
    commit(repo, "code", T0 + 180)
    p = plan(repo, events=[gate_event(NOW - timedelta(days=9))])
    assert p["tests"] == TESTS[:3], "300 s of changed test files run; nothing else fits"
    edit(repo, {"hook/run.sh": "false\n"}, T0 + 240)
    p = plan(repo, events=[gate_event(NOW - timedelta(days=9))])
    assert p["tests"] == TESTS[:3] and p["budget"]["always_left_out"] == TESTS[3:]
    assert p["owed"][-1].startswith("budget: 5 file(s)")


def test_the_order_inside_the_budget(repo):
    """must_run, then outside the table, then not run within We, then the rest."""
    edit(repo, {"hook/run.sh": "false\n"})
    units = {t: r for t, r in UNITS.items() if t != TESTS[5]}
    git(repo, "checkout", "-q", "main")
    table(repo, git(repo, "rev-parse", "main~1"), units=units)
    commit(repo, "a table without test_f", T0 + 90)
    git(repo, "checkout", "-q", "-B", "feat")
    edit(repo, {"hook/run.sh": "false\n"})
    ran = gate_event(tier="scoped", tests=[t for t in TESTS if t != TESTS[2]], call_site="merge_gate")

    def of(seconds):
        return plan(repo, config(budget={"seconds": seconds, "failure_window_s": DAY, "execution_window_s": 2 * DAY,
                                         "recent_window_s": 7 * DAY, "min_points": 10,
                                         "must_run": {TESTS[7]: {"record": "a record"}}}), events=[ran])["tests"]
    assert of(100) == [TESTS[7]]
    assert of(200) == [TESTS[5], TESTS[7]]
    assert of(300) == [TESTS[2], TESTS[5], TESTS[7]]


# ============================================================================================== owed runs are main's

def _landed(at: datetime, gate: str, task: str = "t1") -> dict:
    return {"event_type": "dispatch_finished", "event_id": f"fin-{task}", "timestamp": at.isoformat(),
            "payload": {"task_id": task, "outcome": "merged", "branch": f"b-{task}", "merge": {
                "commit": "d" * 40, "gate_evidence": {"source": "merge_gate", "gate": {"ok": True, "gate_run": gate}}}}}


def _owing(at: datetime, eid: str, owed=("no_slices",), **kw) -> dict:
    return gate_event(at, eid, tier="scoped", call_site="merge_gate", owed=list(owed), tests=[TESTS[0]], **kw)


def test_a_landing_with_owed_causes_brings_mains_run_forward_once():
    # SEL-294, AD-034 ADDENDUM 53, Amendment 53.1: due "for a landing with `owed` causes once `owed_every_s` (12 hours by
    # default) has passed since the last run started". The last run here is 13 hours old; it was 5.
    cfg, h = config(), timedelta(hours=1)
    ev = [gate_event(NOW - 13 * h, "s0"), _owing(NOW - 4 * h, "g1"), _landed(NOW - 4 * h, "g1"),
          _owing(NOW - 3 * h, "g2"), _landed(NOW - 3 * h, "g2", "t2")]
    why = GP.scheduled_due(ev, cfg, idle=True, now=NOW)
    assert why and why.startswith("owed: 2 change(s)") and "no_slices" in why
    assert GP.scheduled_due(ev, cfg, idle=False, now=NOW) is None, "work that waits goes first"
    assert GP.scheduled_due(ev, cfg, idle=False, now=NOW + timedelta(days=1)).startswith("owed: "), "but not for long"
    run = gate_event(NOW - 2 * h, "s1")
    assert GP.scheduled_due(ev + [run], cfg, idle=True, now=NOW) is None, "one run covers both"
    # A change that landed while the run was going is not in it.
    late = gate_event(NOW - h, "s2", started_at=(NOW - 3.5 * h).isoformat())
    assert [x["task_id"] for x in GP.owed_landings(ev + [late])] == ["t2"]


def test_a_landing_whose_gate_judged_the_change_owes_nothing():
    ev = [gate_event(NOW - timedelta(hours=5), "s0"),
          gate_event(NOW - timedelta(hours=4), "g1", tier="scoped", call_site="merge_gate"),
          _landed(NOW - timedelta(hours=4), "g1")]
    assert GP.scheduled_due(ev, config(), idle=True, now=NOW) is None


def test_an_owed_gate_is_charged_with_any_file_it_did_not_run():
    h = timedelta(hours=1)
    ev = [gate_event(NOW - 5 * h, "s0"),
          _owing(NOW - 4 * h, "g1", ("coverage_map_stale: x",), branch="b-t1", task_id="t1",
                 budget={"seconds": 250, "left_out": []}), _landed(NOW - 4 * h, "g1"),
          gate_event(NOW - h, "s1", outcome="fail", failed_files=[TESTS[0], TESTS[3]])]
    assert [(x["test"], x["attributed"]) for x in GB.escapes(ev, ev[-1])] == [(TESTS[3], True)]


def test_nothing_holds_a_launch_for_a_stale_table():
    assert not hasattr(GATE, "launch_hold") and not hasattr(GP, "scheduled_hold")


# ================================================================================ Part C: with nothing declared

@pytest.mark.parametrize("command, test_command, root", [
    ("/x/python -m pytest tests/ -q -p no:cacheprovider", "/x/python -m pytest {tests} -q -p no:cacheprovider", "tests"),
    ('env P="$(pwd -P)${P:+:$P}" python -m pytest -q -n 6 src/tests', 'env P="$(pwd -P)${P:+:$P}" python -m pytest -q '
     '-n 6 {tests}', "src/tests"),
])
def test_a_test_command_is_derived_from_one_pytest_call_on_one_directory(command, test_command, root):
    cfg = GP.load_gate_config(None, command)
    assert (cfg["test_command"], cfg["test_root"], cfg["unbounded"]) == (test_command, root, None)
    assert GP.declared(cfg) and cfg["budget"]["seconds"] == 250
    assert cfg["test_globs"] == [f"{root}/**/test_*.py", f"{root}/**/*_test.py"]


@pytest.mark.parametrize("command", ["make ci-local", "bash scripts/seed.sh && make gate-task", "pytest", "pytest a b",
                                     "pytest tests/test_a.py", "pytest --maxfail 2 tests", "pytest tests | tee log",
                                     "pytest /abs/tests", "pytest 'unclosed"])
def test_a_gate_command_that_is_anything_else_runs_as_it_is_and_says_unbounded(repo, command):
    cfg = GP.load_gate_config(None, command)
    assert not GP.declared(cfg) and cfg["unbounded"]
    edit(repo, CODE)
    p = GP.plan(repo, cfg, base="main", gate_command=command, events=[], branch="feat")
    assert p["tier"] == GP.TIER_FULL and p["reason"].startswith("unbounded: ") and p["owed"] == []
    rec = GP.record_payload(p, {"outcome": "pass", "seconds": 1.0, "exit_code": 0}, call_site="merge_gate", events=[])
    assert rec["unbounded"] == p["unbounded"]
    assert any("whole of dispatch.gate_command" in w for w in GP.warnings(cfg, command, []))


def test_a_projects_own_key_wins_and_none_is_no_way_out_of_the_budget():
    own = {"seconds": 1000, "failure_window_s": 1, "execution_window_s": 2, "recent_window_s": 3, "min_points": 4}
    cfg = GP.load_gate_config({"budget": own, "full_every_s": 60}, SUITE)
    assert cfg["budget"]["seconds"] == 1000 and cfg["full_every_s"] == 60 and cfg["full_overdue_s"] == 172800
    assert GP.load_gate_config({"budget": "none"}, SUITE)["budget"]["seconds"] == 250


def test_every_default_has_its_basis_beside_it():
    text = GP.DEFAULTS_FILE.read_text(encoding="utf-8").splitlines()
    for key in yaml.safe_load("\n".join(text)):
        at = next(i for i, line in enumerate(text) if line.startswith(f"{key}:"))
        if key != "budget":
            assert text[at - 1].startswith("#"), f"{key} has no basis above it"
    assert "seldon.core" in (Path(GP.__file__).parents[2] / "pyproject.toml").read_text(encoding="utf-8")


def test_adoption_writes_the_block(tmp_path):
    config = {"dispatch": {"gate_command": SUITE}}
    answers = {"branch": "main", "standing_band_ref": "x#y"}
    added = AD.plan(tmp_path, config, answers, {})["dispatch"]
    assert added["gate"] == {"test_command": SCOPED, "test_root": "tests"}
    written = yaml.safe_load("\n".join(AD.render_lines({"gate": added["gate"]}, "")))
    assert GP.load_gate_config(written["gate"], SUITE)["test_command"] == SCOPED
    assert "gate" not in AD.plan(tmp_path, {"dispatch": {"gate_command": "make ci"}}, answers, {})["dispatch"]
    assert "gate" not in AD.plan(tmp_path, {"dispatch": {"gate_command": SUITE, "gate": {}}}, answers, {})["dispatch"]


def test_the_file_adoption_and_project_new_write_loads_as_a_planned_gate(adoptee, kit):  # noqa: F811
    """`seldon project new --dispatch` writes through the same `adoption` and `write_adoption`."""
    answers = {k: d for k, _q, d in AD.questions(adoptee, yaml.safe_load(PROJECT_YAML), AD.kit_config(kit), kit)}
    AD.write_adoption(adoptee, AD.adoption(adoptee, {**answers, "gate_command": SUITE}, kit_dir=kit))
    text = (adoptee / "seldon.yaml").read_text(encoding="utf-8")
    assert "gate_defaults.yaml" in text, "the block says where every other key is"
    gate = D.load_dispatch_config(adoptee, yaml.safe_load(text))["gate"]
    assert (gate["test_command"], gate["budget"]["seconds"], gate["unbounded"]) == (SCOPED, 250, None)
