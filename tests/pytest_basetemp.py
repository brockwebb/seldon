"""A seldon test session takes a private basetemp and removes only that (SEL-166; SQ-010 ADDENDUM 02 D3.3).

**Disk bound (SQ-010 ADDENDUM 02 D3.3).** squiddy/docs/evidence/sq010/disk_incident.md: on 2026-10-11 the suites'
basetemps under `$TMPDIR/pytest-of-<user>` held about 1.1 GB when the data volume filled. pytest's default retention
keeps the last three sessions' directories, and the many suites on this machine (squiddy's, seldon's, the dispatcher's
gates) each kept theirs. So a seldon session removes its own basetemp when it ends, passed or failed.

**Why the basetemp is private, outside pytest's shared numbered root (SEL-166, answering factory's filing cdeb2ec7;
factory FAC-230 made the same change).** Until SEL-166 this module removed the session's own numbered
`pytest-of-<user>/pytest-N` at session teardown, while the process was still alive. pytest numbers a new basetemp
one past the highest existing (`_pytest/pathlib.py make_numbered_dir`), so another session starting in that window
took N again, and this session's atexit (`register_cleanup_lock_removal`) then unlinked THAT session's `.lock`; an
unlocked numbered directory is fair game to any later session's cleanup, so a live basetemp was deleted. Factory
reproduced it (factory:docs/evidence/fac230/reproduce.py, cause.md): 17 of 40 and 14 of 40 victims lost their
basetemp, 0 in the controls, and OODA-235's merge gate lost 802 tests to it.

The fix: when no `--basetemp` was given, the controller sets one in a directory from `tempfile.mkdtemp`. Its random
name is never reused by another session and never matched by pytest's numbered-directory cleanup, and an explicit
basetemp takes no lock and registers no atexit, so nothing this session does reaches another session's directory. The
basetemp is `<private root>/basetemp`, not the mkdtemp directory itself, because pytest removes and re-makes a given
basetemp that exists, and the unique mkdtemp name must stay ours throughout. pytest-xdist hands each worker
`<basetemp>/popen-gw<N>`, so the workers' directories sit under the same private root, and the controller removes the
root whole at the end (`pytest_unconfigure`, after pytest's own `pytest_sessionfinish` has read the basetemp). Nothing
under `pytest-of-<user>` is touched. A `--basetemp` the user gave is theirs, as before: the plugin neither chooses nor
removes it.

**Why not pytest's own `tmp_path_retention_policy = "none"`.** Under "none" a session takes no lock on its own
basetemp (`_pytest/pathlib.py make_numbered_dir_with_cleanup`: "Only lock the current dir when keep is not 0"), and
at exit it deletes every unlocked numbered basetemp in the shared root, which includes the directories of other
pytest sessions still running. Found 2026-10-11 by SQ-010 ADDENDUM 02 D3: a seldon session under "none" lost its
live test project mid-test, and a running squiddy test (test_r160) lost its files.

Registered by `tests/conftest.py` (`pytest_plugins`), and loadable on its own with `-p tests.pytest_basetemp`, which
is how `tests/test_pytest_tmp_retention.py` and `tests/test_sel166_private_basetemp.py` run it against toy suites.
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import pytest

#: name prefix of a seldon session's private temp root; pytest's basetemp is `<root>/basetemp`
PRIVATE_ROOT_PREFIX = "seldon-pytest-"
#: the attribute on the config recording the private root this plugin chose (absent when it chose none)
_ROOT_ATTR = "_seldon_private_basetemp_root"


def _temproot() -> Path:
    """The directory pytest itself would put `pytest-of-<user>` in (`_pytest/tmpdir.py getbasetemp`): the private root
    goes where the session's temp files went before, and a test that isolates pytest with `PYTEST_DEBUG_TEMPROOT`
    isolates this root too."""
    return Path(os.environ.get("PYTEST_DEBUG_TEMPROOT") or tempfile.gettempdir())


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    # tryfirst: pytest's tmpdir plugin reads `config.option.basetemp` in its own pytest_configure. An xdist worker
    # (`workerinput`) is handed `<controller basetemp>/popen-gw<N>` by the controller, so it chooses nothing.
    if config.option.basetemp is not None or hasattr(config, "workerinput"):
        return
    root = Path(tempfile.mkdtemp(prefix=PRIVATE_ROOT_PREFIX, dir=_temproot())).resolve()
    setattr(config, _ROOT_ATTR, root)
    config.option.basetemp = str(root / "basetemp")


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    root = getattr(config, _ROOT_ATTR, None)
    if root is None:
        return  # a --basetemp the user gave is theirs to keep; a worker's directory goes with the controller's root
    # No ignore_errors: a root that cannot be removed is a leak, and a leak is reported, not swallowed.
    shutil.rmtree(root)
