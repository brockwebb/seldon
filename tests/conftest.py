"""
Shared fixtures for Seldon test suite.

Neo4j fixtures:
- FAIL (not skip) when Neo4j is unreachable or its credentials are unresolved, unless
  SELDON_TESTS_ALLOW_NEO4J_SKIP=1 excuses the tier explicitly. A skipped tier reported as a
  green suite was the defect (ai-readiness-kg/cc_tasks/2026-09-16_neo4j_fixture_fails_not_skips.md:
  an ordinary shell printed `1177 passed, 730 skipped, EXIT=0`).
- Credentials come from `seldon.config.resolve_neo4j_credentials`, the resolver production uses.
- Use a dedicated, per-process database to avoid polluting production databases
  and to keep concurrent pytest processes from wiping each other's fixtures.
  The name is resolved once in `tests/testdb.py` — see that module for the
  resolution order and the sweeper's safety argument.
- Clear the test database before each test that uses it.
"""
import itertools
import os
import uuid
from pathlib import Path

import pytest

from seldon.config import NEO4J_CREDENTIAL_ENV_PAIRS, resolve_neo4j_credentials
from tests.testdb import (
    TEST_DATABASE,
    TEST_DATABASE_IS_EPHEMERAL,
    TEST_PROJECT_DATABASE,
    create_database,
    drop_database,
    sweep_stale_test_databases,
)

# ── Session identity isolation ────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _no_inherited_session_identity(monkeypatch):
    """Run every test with no session id inherited from the process that launched pytest.

    `get_current_session` reads `SELDON_SESSION_ID` and `CLAUDE_CODE_SESSION_ID` before any
    file (ai-readiness-kg/cc_tasks/2026-09-16_session_id_names_the_process.md decision 1), and
    a suite run from inside a Claude Code session inherits the second. Left in place, every
    file-based session test would read the runner's id instead of the file it wrote. A test
    that wants an environment id sets it itself.
    """
    import seldon.config as config
    # The CC markers too: `resolve_cli_actor` reads them, and a suite run from a CC session
    # would otherwise stamp `cc` where a terminal run stamps `human`.
    for var in (*config.SESSION_ENV_VARS, *config.CC_ENV_MARKERS):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(config, "_process_session_id", None)


# ── A private basetemp, removed whole (SQ-010 ADDENDUM 02 D3.3; SEL-166) ──────
# A plugin, not an imported fixture: it sets `--basetemp` in a tryfirst pytest_configure and removes it in
# pytest_unconfigure on the controller, where an xdist run has no session fixtures. See tests/pytest_basetemp.py.

pytest_plugins = ["tests.pytest_basetemp"]


# ── Zero model calls by default (AD-036-R9, run on the session since SEL-043, AD-036-R28) ─────────────────────────

from tests import r9_shim as _r9  # noqa: E402


# ── Every child imports the tree under test (SEL-172) ─────────────────────────────────────────────────────────────
# A dispatched session's environment has no PYTHONPATH (SEL-114), so a test's stand-in session's children imported the
# installed seldon (the primary checkout), not this tree: 51 test files in the gate tested main's code. The hook gives
# every child the tree back and, where the tree is not the installed checkout, fails the session naming any child
# that still imported the installed one. See tests/sel172_sensor.py and tests/sel172_child_tree/sitecustomize.py.

from tests import sel172_sensor as _sel172  # noqa: E402


def pytest_configure(config):
    _r9.pytest_configure(config)
    _sel172.pytest_configure(config)


def pytest_report_header(config):
    return _sel172.pytest_report_header(config)


def pytest_sessionfinish(session, exitstatus):
    _r9.pytest_sessionfinish(session, exitstatus)
    _sel172.pytest_sessionfinish(session, exitstatus)


# ── Free-space isolation (SQ-010 ADDENDUM 02 D3.4; DN-043 R-184) ──────────────

#: What every test's disk probe reports: a petabyte, so no test's outcome depends on how full this machine is.
FAKE_FREE_BYTES = 10 ** 15


@pytest.fixture(autouse=True)
def _disk_free_is_a_fake(monkeypatch):
    """No test reads the machine's free space. The dispatcher's c12 compares free space with a launch's need;
    on 2026-10-11 squiddy's factory tests failed `ceiling disk` because the real volume was full, an outcome
    that was the machine's and not the code's. Set through the environment so a child process a test starts
    reads the same fake. A test that wants a shortfall sets its own value."""
    from seldon.core import dispatch as D
    monkeypatch.setenv(D.DISK_FREE_ENV, str(FAKE_FREE_BYTES))


# ── Model lock isolation (AD-035) ─────────────────────────────────────────────

@pytest.fixture(scope="session")
def _fixture_models_home(tmp_path_factory):
    from tests.models_fixture import write_models_home
    return write_models_home(tmp_path_factory.mktemp("models_home"))


@pytest.fixture(autouse=True)
def _isolated_models_home(monkeypatch, _fixture_models_home):
    """Every test reads a fixture model lock, never the live one, and never refreshes it.

    The live `models/models.lock.yaml` moves when a model ships, and `cc register` and a
    dispatch launch call `seldon.models.ensure_fresh`, which against the live registry could make
    four model calls. The fixture's registry turns both switches off. Set through monkeypatch, so
    a scaffold that points the variable at its own project's lock is undone after the test.
    """
    monkeypatch.setenv("SELDON_MODELS_HOME", str(_fixture_models_home))


# ── Main's child stays in the test's process (SEL-294) ─────────────────────────

@pytest.fixture(autouse=True)
def _mains_child_is_inline(monkeypatch):
    """A pass a test drives leaves no process behind: where it would start main's detached child
    (`dispatch_main_run._spawn`), the child's work is done before the pass goes on. Yields the real `_spawn`, for the
    tests that want the process."""
    from pathlib import Path

    from seldon.commands import dispatch as S
    from seldon.commands import dispatch_main_run as MAIN

    def inline(project_dir, cfg, path, idle):
        _dir, _config, driver, database, domain_config, session_id = S._open_project()
        try:
            MAIN.run_child(Path(project_dir), lambda: cfg, idle=idle, session_id=session_id, driver=driver,
                           database=database, domain_config=domain_config)
        finally:
            driver.close()
    real = MAIN._spawn
    monkeypatch.setattr(MAIN, "_spawn", inline)
    return real


# ── Scratch isolation (SEL-283) ───────────────────────────────────────────────

_scratch_homes = itertools.count()


@pytest.fixture(autouse=True)
def _isolated_scratch_home(monkeypatch, tmp_path_factory):
    """A launch a test drives makes its session's `TMPDIR` under the test session's own folder, never in the machine's
    `~/.seldon/tmp`. Set through the environment, so a supervisor or a pass a test starts makes its folders there too.

    One home per test, not per worker (ADDENDUM 01): `sweep_scratch` reads a home that exists, so with a shared one a
    test's result depended on whether an earlier test had made a launch folder. Numbered, not named for the test,
    because a Unix socket path holds about 104 bytes; not made here, because a new machine has none."""
    home = tmp_path_factory.getbasetemp() / f"_h{next(_scratch_homes)}" / "scratch_home"
    monkeypatch.setenv("SELDON_SCRATCH_HOME", str(home))


# ── Event store fixtures ──────────────────────────────────────────────────────

@pytest.fixture
def project_dir(tmp_path):
    """Temp directory simulating a Seldon project root."""
    return tmp_path


@pytest.fixture
def sample_artifact_id():
    return str(uuid.uuid4())


# ── Neo4j fixtures ────────────────────────────────────────────────────────────

# TEST_DATABASE / TEST_PROJECT_DATABASE are imported from tests.testdb and
# re-exported here because most test modules already import them from conftest.
__all__ = ["TEST_DATABASE", "TEST_PROJECT_DATABASE"]


#: The only way to excuse the Neo4j tier. Nothing on the development machine sets it; an
#: environment with no Neo4j (CI) sets it on purpose, and the excuse is then on the record.
ALLOW_NEO4J_SKIP_ENV = "SELDON_TESTS_ALLOW_NEO4J_SKIP"


def _neo4j_creds():
    """Return ``(uri, username, password)``; either credential may be ``None`` (unresolved)."""
    username, password = resolve_neo4j_credentials()
    return os.getenv("NEO4J_URI", "bolt://localhost:7687"), username, password


def _neo4j_unavailable_reason():
    """Return why the Neo4j tier cannot run, or ``None`` when it can."""
    uri, username, password = _neo4j_creds()
    if username is None or password is None:
        pairs = " or ".join(f"{u}/{p}" for u, p in NEO4J_CREDENTIAL_ENV_PAIRS)
        missing = [n for n, v in (("username", username), ("password", password)) if v is None]
        return (f"Neo4j credentials unresolved ({' and '.join(missing)}): export {pairs}. "
                "No file is read for them (seldon/.env is loaded only by "
                "load_project_config, never by the test suite).")
    try:
        from neo4j import GraphDatabase
        driver = GraphDatabase.driver(uri, auth=(username, password))
        try:
            with driver.session() as session:
                session.run("RETURN 1")
        finally:
            driver.close()
    except Exception as exc:  # any connect/auth failure is the reason, reported verbatim
        return f"Neo4j not usable at {uri} as {username!r}: {type(exc).__name__}: {exc}"
    return None


@pytest.fixture(scope="session")
def neo4j_available():
    """Session-scoped gate for every Neo4j-backed test.

    Fails when the tier cannot run. Skips only when ``SELDON_TESTS_ALLOW_NEO4J_SKIP=1``: a
    skipped test is a distinct outcome so a reader can refuse to count it (TAP ``# SKIP``,
    JUnit ``<skipped/>``), and an excused test is excused explicitly, by someone, on the record.
    """
    reason = _neo4j_unavailable_reason()
    if reason is None:
        return True
    if os.getenv(ALLOW_NEO4J_SKIP_ENV) == "1":
        pytest.skip(f"{reason} (excused by {ALLOW_NEO4J_SKIP_ENV}=1)")
    pytest.fail(f"{reason} Set {ALLOW_NEO4J_SKIP_ENV}=1 only to excuse the Neo4j tier "
                "on purpose.", pytrace=False)


@pytest.fixture(scope="session")
def neo4j_driver(neo4j_available):
    """Session-scoped Neo4j driver bound to this process's test database.

    Creates the database at session start (after reclaiming orphans left by
    interrupted runs) and drops it at session teardown, so concurrent pytest
    processes never share graph state.

    Yields:
        A connected `neo4j.Driver`.
    """
    from neo4j import GraphDatabase
    uri, username, password = _neo4j_creds()
    driver = GraphDatabase.driver(uri, auth=(username, password))

    try:
        # Self-healing: an interrupted run leaves its database behind. Reclaim
        # only those whose owning process is gone (see tests/testdb.py).
        sweep_stale_test_databases(driver)
        create_database(driver, TEST_DATABASE)
        yield driver
    finally:
        if TEST_DATABASE_IS_EPHEMERAL:
            # TEST_PROJECT_DATABASE is created on demand by the ontology tests;
            # drop_database is a no-op when it was never created.
            drop_database(driver, TEST_PROJECT_DATABASE)
            drop_database(driver, TEST_DATABASE)
        driver.close()


@pytest.fixture(autouse=False)
def clean_test_db(neo4j_driver):
    """
    Clear all nodes and relationships in the test database before each test.
    Use this fixture in tests that write to Neo4j.
    """
    with neo4j_driver.session(database=TEST_DATABASE) as session:
        session.run("MATCH (n) DETACH DELETE n")
    yield


@pytest.fixture(autouse=True)
def _neo4j_tests_start_on_an_empty_graph(request):
    """SEL-091: every test that uses `neo4j_driver` starts on an empty graph, not only the ones that ask.

    The database is per pytest process and xdist worker (`tests/testdb.py`), so every test a worker runs shares it, and
    a test that asked for no `clean_test_db` read whatever the worker's earlier tests left. One leftover dispatcher
    claim (`test_dispatch_launch.py`'s claim-in-flight tests leave `t1` `in_progress`, on purpose) made a later
    `seldon dispatch once` hold on c6 and launch nothing, exit 0: SEL-076's round-two red, which passed alone. That is
    an order-dependent test, and the repair is the cleaner in the victim's setup (Shi et al., iFixFlakies, ESEC/FSE
    2019), here applied once to every victim. Autouse function fixtures are set up before the test's other function
    fixtures, so a fixture that seeds the graph seeds it after the clear. No broader-scoped fixture seeds this database.
    """
    if "neo4j_driver" in request.fixturenames:
        request.getfixturevalue("clean_test_db")
    yield


@pytest.fixture
def test_db_session(neo4j_driver, clean_test_db):
    """Provide a session to the test database, with the db pre-cleared."""
    with neo4j_driver.session(database=TEST_DATABASE) as session:
        yield session
