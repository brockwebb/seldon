"""REVIEW-032: the test that shows the finding still queued, F-06, red on ec7196ee. SEL-397 moves it into `tests/`.

Run from the repository root (it sits outside `tests/`, so its fixtures are named):
`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest -p no:cacheprovider <this file>`
F-01 to F-05 are in `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py` (SEL-396). No test reaches a live Neo4j.
"""
from __future__ import annotations

from click.testing import CliRunner

from seldon.commands.init import init_command
from tests.test_no_login_is_tried_without_a_password import no_credentials, offered  # noqa: F401


# --------------------------------------- F-06: a project whose first init had no password can still get its database

def test_f06_init_run_again_with_a_password_reaches_the_database_step(offered, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    CliRunner().invoke(init_command, ["no-password-probe"])
    monkeypatch.setenv("NEO4J_PASSWORD", "given")
    again = CliRunner().invoke(init_command, ["no-password-probe"])
    assert ("neo4j", "given") in [auth for _, auth in offered()], again.output
