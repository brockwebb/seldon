"""SEL-316 (seldon DIAG-015, condition 4): a finish reads the graph again after Neo4j has restarted.

`cc_tasks/2026-12-26_SEL-316_a_finish_reads_the_graph_again_after_neo4j_has_restarted.md`.
Why this change and this value: `docs/evidence/finish_after_neo4j_restart/choice.md`.

On 2026-12-25 a supervisor opened its driver at 10:01Z, Neo4j restarted while the session ran, and at 10:53Z the finish's
first read was handed the pooled connection from before the restart. It failed, and finished work was blocked
`database_unavailable`. The shared Neo4j is never stopped here: a TCP relay on a free port stands between the driver and
the server, and cutting its connections is what a restart looks like from the driver's side.
"""
from __future__ import annotations

import os
import socket
import threading
import time
from urllib.parse import urlsplit

import pytest

import seldon.config as C
from seldon.commands import dispatch as S
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub

#: The idle limit the tests give the driver, and a wait longer than it, so that no test sleeps through the real limit.
SHORT_IDLE_S = 0.05
PAST_SHORT_IDLE_S = 0.2
#: "No more than today plus a few seconds": a refused local connection answers in milliseconds.
DOWN_ANSWER_S = 5.0


class Relay:
    """A TCP relay to the real server. `restart()` ends every open connection and goes on accepting new ones; `down()`
    ends them and accepts nothing, so a new connection is refused, as with a stopped server."""

    def __init__(self, target: tuple[str, int]):
        self.target, self.accepted = target, 0
        self._pairs: list[tuple[socket.socket, socket.socket]] = []
        self._lock = threading.Lock()
        self._listener = socket.create_server(("127.0.0.1", 0))
        self.uri = f"bolt://127.0.0.1:{self._listener.getsockname()[1]}"
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self) -> None:
        while True:
            try:
                client, _ = self._listener.accept()
            except OSError:
                return      # the listener was closed by `down()`
            server = socket.create_connection(self.target)
            with self._lock:
                self.accepted += 1
                self._pairs.append((client, server))
            for a, b in ((client, server), (server, client)):
                threading.Thread(target=self._pump, args=(a, b), daemon=True).start()

    @staticmethod
    def _pump(src: socket.socket, dst: socket.socket) -> None:
        try:
            while data := src.recv(65536):
                dst.sendall(data)
        except OSError:
            pass            # the other direction, or `restart()`, ended this pair
        finally:
            for s in (src, dst):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass    # already ended

    def restart(self) -> None:
        with self._lock:
            pairs, self._pairs = self._pairs, []
        for pair in pairs:
            for s in pair:
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass    # already ended
                s.close()

    def down(self) -> None:
        # `shutdown` wakes the thread blocked in `accept`; `close` alone leaves the port listening until it returns.
        try:
            self._listener.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass            # macOS answers ENOTCONN for a listening socket
        self._listener.close()
        self.restart()


@pytest.fixture
def relay(neo4j_driver):
    at = urlsplit(os.getenv("NEO4J_URI", "bolt://localhost:7687"))
    r = Relay((at.hostname, at.port or 7687))
    yield r
    r.down()


@pytest.fixture
def short_idle(monkeypatch):
    # raising=False: on the code before SEL-316 there is no limit to shorten, and the test must fail on the read.
    monkeypatch.setattr(C, "NEO4J_LIVENESS_CHECK_IDLE_S", SHORT_IDLE_S, raising=False)


@pytest.fixture
def relayed_driver(relay, short_idle):
    driver = C.get_neo4j_driver({"neo4j": {"uri": relay.uri}})
    yield driver
    driver.close()


def _seed(driver, state: str = "in_progress") -> str:
    with driver.session(database=NEO4J_DB) as s:
        s.run("CREATE (:ResearchTask {artifact_id: 'sel316', state: $state})", state=state).consume()
    return "sel316"


def test_the_state_is_read_after_the_server_came_back(relay, relayed_driver, neo4j_driver):
    tid = _seed(neo4j_driver)
    assert S._state_of(relayed_driver, NEO4J_DB, tid) == "in_progress"
    relay.restart()
    time.sleep(PAST_SHORT_IDLE_S)
    assert S._state_of(relayed_driver, NEO4J_DB, tid) == "in_progress"


def test_a_server_that_is_down_is_still_unavailable_and_answers_as_soon(relay, relayed_driver, neo4j_driver):
    tid = _seed(neo4j_driver)
    assert S._state_of(relayed_driver, NEO4J_DB, tid) == "in_progress"
    relay.down()
    time.sleep(PAST_SHORT_IDLE_S)
    t0 = time.monotonic()
    with pytest.raises(S.DATABASE_UNAVAILABLE):
        S._state_of(relayed_driver, NEO4J_DB, tid)
    assert time.monotonic() - t0 < DOWN_ANSWER_S


def test_a_connection_in_steady_use_is_kept(relay, neo4j_driver):
    """With the real limit, reads that follow one another share one connection and none is opened again."""
    tid = _seed(neo4j_driver)
    driver = C.get_neo4j_driver({"neo4j": {"uri": relay.uri}})
    try:
        for _ in range(5):
            S._state_of(driver, NEO4J_DB, tid)
    finally:
        driver.close()
    assert relay.accepted == 1


def _finish_through(relay, tmp_path, neo4j_driver, monkeypatch, event) -> list:
    """One serial pass over the relay: the session ends green, then `event` happens to the server before the finish's
    first read of the graph. Returns the task's finish records and the pass's result."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setenv("NEO4J_URI", relay.uri)
    p = make_project(tmp_path)
    add_task(p, "a")
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "a", "2026-12-26T00:00:01Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "worktree_name": "a"}})
    real = S._gate_reading
    happened = []

    def reading(*a, **kw):
        out = real(*a, **kw)
        if not happened:
            happened.append(True)
            event()
            time.sleep(PAST_SHORT_IDLE_S)
        return out
    monkeypatch.setattr(S, "_gate_reading", reading)
    res = run_cli(p, dispatch_group, ["once"])
    assert happened, res.output
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED], res


def test_a_finish_after_a_restart_merges_the_finished_work(relay, short_idle, tmp_path, neo4j_driver, monkeypatch):
    finished, res = _finish_through(relay, tmp_path, neo4j_driver, monkeypatch, relay.restart)
    assert [f["outcome"] for f in finished] == ["merged"], (finished, res.output)


def test_a_finish_while_the_server_is_down_is_database_unavailable(relay, short_idle, tmp_path, neo4j_driver,
                                                                   monkeypatch):
    finished, res = _finish_through(relay, tmp_path, neo4j_driver, monkeypatch, relay.down)
    assert [f["outcome"] for f in finished] == ["database_unavailable"], (finished, res.output)
    assert finished[0]["ok"] is False and finished[0]["database_error"].startswith("ServiceUnavailable"), finished


def test_a_driver_that_does_not_know_the_setting_is_still_made(monkeypatch):
    """`pyproject.toml` allows drivers from before the setting; they refuse an unknown key with ConfigurationError."""
    from neo4j import GraphDatabase
    from neo4j.exceptions import ConfigurationError
    calls = []

    def older(uri, **kw):
        calls.append(kw)
        if C.LIVENESS_SETTING in kw:
            raise ConfigurationError(f"Unexpected config keys: {C.LIVENESS_SETTING}")
        return "a driver"
    monkeypatch.setattr(GraphDatabase, "driver", older)
    assert C.get_neo4j_driver({"neo4j": {"uri": "bolt://127.0.0.1:1"}}) == "a driver"
    assert len(calls) == 2 and calls[1].keys() == calls[0].keys() - {C.LIVENESS_SETTING}


def test_any_other_configuration_error_is_raised():
    from neo4j.exceptions import ConfigurationError
    with pytest.raises(ConfigurationError):
        C.get_neo4j_driver({"neo4j": {"uri": "no-such-scheme://127.0.0.1:1"}})
