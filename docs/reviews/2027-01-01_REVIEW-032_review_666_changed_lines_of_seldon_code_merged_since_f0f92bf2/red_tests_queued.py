"""REVIEW-032: the tests that show the queued findings, red on ec7196ee. The follow-up tasks move them into `tests/`.

Run from the repository root (they sit outside `tests/`, so its fixtures are named):
`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest -p no:cacheprovider <this file>`
F-01 to F-05 are the first follow-up's, F-06 the second's. No test reaches a live Neo4j.
"""
from __future__ import annotations

import pytest
from click.testing import CliRunner

from seldon.commands.gate import _print_plan
from seldon.commands.init import init_command
from seldon.core import completion_gate as CG
from seldon.core import decisions as dr
from tests import test_a_block_on_mains_red_is_regated_when_the_red_files_pass as R42
from tests import test_a_gate_runs_the_file_its_own_branch_was_last_red_on as OWN
from tests.test_a_gate_runs_the_file_its_own_branch_was_last_red_on import repo as own_repo  # noqa: F401
from tests.test_loop001_register_seq import repo  # noqa: F401
from tests.test_no_login_is_tried_without_a_password import no_credentials, offered  # noqa: F401
from tests.test_sel373_an_amendment_and_a_closing_between_checkouts import _amending_record, _deprecate


# ------------------------------------------------------- F-01: a pass on a dirty tree does not answer the branch's red

def test_f01_a_pass_on_a_dirty_tree_leaves_the_branchs_red_a_candidate(own_repo):  # noqa: F811
    p = OWN.plan(own_repo, [OWN.gate(3, OWN.MINE, **OWN.RED_HERE),
                            OWN.gate(2, OWN.MINE, tests=[OWN.RED, OWN.OWN], dirty=True)])
    assert OWN.RED in p["tests"]


# ------------------------------------------- F-02: an amending record that cannot be read refuses the closing (R18)

def test_f02_a_pending_record_that_cannot_be_read_refuses_a_closing(repo):  # noqa: F811
    wa = repo.parent / "wt-a"
    _amending_record(wa)
    [p] = dr.Register("proj", wa).pending_files()
    p.write_text("<<<<<<< ours\n\t: [", encoding="utf-8")
    with pytest.raises(dr.RegisterError, match="cannot be read"):
        _deprecate(repo.parent / "wt-b")


# ----------------------------------------------- F-03: a closure whose commit cannot be placed is still main's red

@pytest.mark.parametrize("commit", [None, "e" * 40], ids=["no_commit", "not_on_main"])
def test_f03_a_standing_closure_that_cannot_be_placed_keeps_the_block_waiting(commit):
    events = [*R42._block(), *R42._landing("fix", R42.FIX, 35), R42._whole("s1", commit, 158, (R42.OTHER,))]
    assert R42._waits(R42._due(events))


# ------------------------------------------------------ F-04: the refusal says what made the evidence short

def test_f04_a_merge_over_a_red_scoped_gate_is_not_said_to_have_deferred_it(tmp_path):
    gate = {"outcome": "fail", "failed_files": ["tests/test_x.py"]}
    events = [{"event_type": "stop_gate", "event_id": "sg", "timestamp": "2026-12-30T10:00:00Z",
               "payload": {"task_id": "me", "verdict": "no_progress", "failed": ["gate"], "gate": gate}},
              {"event_type": "dispatch_finished", "event_id": "fin", "timestamp": "2026-12-30T11:00:00Z",
               "payload": {"task_id": "me", "outcome": "return_unfiled", "stop_gate": {"event_id": "sg"},
                           "merge": {"commit": "a" * 40, "gate_evidence": {
                               "source": "kept_regate", "regate_id": "rg", "checks": 1}}}}]
    got, why = CG.merged_finish(tmp_path, "main", events, "me")
    assert got is None and "kept_regate" in why, why
    assert "had deferred" not in why, why


# ------------------------------------------------------ F-05: `seldon gate plan` says why an own red is in the plan

def test_f05_the_printed_plan_names_a_file_taken_for_the_branchs_own_red(own_repo, capsys):  # noqa: F811
    p = OWN.plan(own_repo, [OWN.gate(3, OWN.MINE, **OWN.RED_HERE), OWN.gate(2, OWN.OTHER, tests=[OWN.RED])])
    assert p["always"]["own_red"] == [OWN.RED]
    _print_plan(p)
    said = [line for line in capsys.readouterr().out.splitlines() if OWN.RED in line]
    assert any(not line.startswith("  test ") for line in said), said


# --------------------------------------- F-06: a project whose first init had no password can still get its database

def test_f06_init_run_again_with_a_password_reaches_the_database_step(offered, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    CliRunner().invoke(init_command, ["no-password-probe"])
    monkeypatch.setenv("NEO4J_PASSWORD", "given")
    again = CliRunner().invoke(init_command, ["no-password-probe"])
    assert ("neo4j", "given") in [auth for _, auth in offered()], again.output
