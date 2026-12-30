"""SEL-371: with no Neo4j password set, no login is tried.

`cc_tasks/2026-12-29_SEL-371_with_no_neo4j_password_set_no_login_is_tried_and_two_test_files_stand_alone.md`.

`get_neo4j_driver` offered the word `password` when none was set. Three wrong logins lock Neo4j for every process on
the machine for 5 s (SEL-363). Now the first use of the graph raises, naming the variables to set, as a graph that
cannot be reached raises on its first use, so a caller that warns and goes on still does.

No test here reaches the live server: `GraphDatabase.driver` is a stand-in, or the address is a listener this file owns.
"""
from __future__ import annotations

import socket
from unittest.mock import patch

import pytest
from neo4j.exceptions import ServiceUnavailable

from seldon.commands import dispatch as S
from seldon.config import NEO4J_CREDENTIAL_ENV_PAIRS, get_neo4j_driver
from seldon.core import dispatch as D
from seldon.core.events import read_events
from tests.dispatch_scaffold import make_project, run_cli

PASSWORD_VARIABLES = [p for _, p in NEO4J_CREDENTIAL_ENV_PAIRS]
#: Port 1 never listens (`tests/test_init.py`).
NO_NEO4J = "bolt://127.0.0.1:1"


@pytest.fixture
def no_credentials(monkeypatch):
    for pair in NEO4J_CREDENTIAL_ENV_PAIRS:
        for name in pair:
            monkeypatch.delenv(name, raising=False)


def _given():
    """What `get_neo4j_driver` hands the driver, which is a stand-in here."""
    with patch("neo4j.GraphDatabase.driver") as driver:
        get_neo4j_driver({"neo4j": {"uri": NO_NEO4J}})
    driver.assert_called_once()
    return driver.call_args.kwargs


@pytest.mark.parametrize("username", [None, "someone"])
def test_no_driver_is_made_with_an_invented_password(no_credentials, monkeypatch, username):
    if username:
        monkeypatch.setenv("NEO4J_USERNAME", username)
    given = _given()
    assert given["auth"] is None, f"a login was made up: {given['auth']}"
    with pytest.raises(ServiceUnavailable) as refused:
        given["resolver"](("127.0.0.1", 1))
    for name in PASSWORD_VARIABLES:
        assert name in str(refused.value)


@pytest.mark.parametrize("name", PASSWORD_VARIABLES)
def test_a_password_that_is_set_is_offered_as_before(no_credentials, monkeypatch, name):
    monkeypatch.setenv(name, "given")
    given = _given()
    assert given["auth"] == ("neo4j", "given") and "resolver" not in given


def test_the_real_driver_sends_nothing_and_raises_once_on_first_use(no_credentials):
    """The driver itself, against a listener of this test's own: nobody connects, and a retried read does not wait."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        server.settimeout(0.2)
        driver = get_neo4j_driver({"neo4j": {"uri": f"bolt://127.0.0.1:{server.getsockname()[1]}"}})
        try:
            with driver.session(database="d") as session, pytest.raises(ServiceUnavailable, match="NEO4J_PASSWORD"):
                session.run("RETURN 1")
            calls = []
            with driver.session(database="d") as session, pytest.raises(ServiceUnavailable, match="NEO4J_PASSWORD") as e:
                session.execute_read(lambda tx: calls.append(tx))
            assert calls == [] and not e.value.is_retryable()
        finally:
            driver.close()
        with pytest.raises(TimeoutError):
            server.accept()


def test_a_dispatch_pass_refuses_as_it_does_when_neo4j_is_down(no_credentials, tmp_path, monkeypatch):
    """The pass opens its driver before its `try`, so only a driver that raises on first use reaches its handler."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("NEO4J_URI", NO_NEO4J)
    p = make_project(tmp_path)
    done = run_cli(p, S.dispatch_group, ["once"])
    assert done.exit_code == 0, done.output
    (refused,) = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_REFUSED]
    assert refused["reason"] == "database_unavailable"
    assert "NEO4J_PASSWORD" in refused["error"]
