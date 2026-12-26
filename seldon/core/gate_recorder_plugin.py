"""SEL-094: the pytest plugin the gate runner loads into every pytest a gate starts.

The runner (`gate_plan.run`) copies this file, alone, into a scratch directory as `seldon_gate_recorder.py`, puts that
directory first on `PYTHONPATH` and `-p seldon_gate_recorder` into `PYTEST_ADDOPTS`, and names a record prefix in
`SELDON_GATE_RECORD_PREFIX`. Nothing in a project's `gate_command` changes. This module therefore imports nothing from
seldon (the gate runs in the project's own interpreter, which need not have seldon installed): the standard library
and pytest's own hooks only (CLAUDE.md section 8).

What it records, for each pytest process the gate starts (the controller only; an xdist worker records nothing):

- **JUnit XML** (pytest's own `junitxml` plugin): `<prefix>.p<pid>.junit.xml`, set as `--junitxml` before `junitxml`
  configures. A `gate_command` that passes its own `--junitxml` keeps it, and the meta file names that path instead.
- **The order** (`<prefix>.p<pid>.order.jsonl`): one row per test, written and flushed as its teardown report
  arrives, so a killed gate keeps every finished test: `nodeid`, `worker` (the xdist gateway id, `gw0`...; `main`
  without xdist), `ordinal` (1-based position in that worker's run), `outcome`, `duration` (setup + call + teardown),
  each phase's seconds, and `ended_at` (epoch seconds the controller received the teardown report). JUnit XML under xdist names neither the worker nor the order, and the order is what
  replays an order-dependent red (SEL-091; Gyori et al., ISSTA 2015).
- **What was deselected** (SEL-326): `deselected_files` in the meta, the files of which at least one test was collected
  and then left out (`-m`, `-k`), sorted absolute paths. pytest ends with the same exit 5 for a file whose every test is
  deselected and for a file that holds none; this tells them apart. Under xdist the workers collect and load no
  recorder, so the list is empty there; `gate_plan._without_tests` asks with `--collect-only`, which xdist does not
  distribute.
- **The meta** (`<prefix>.p<pid>.meta.json`): the pytest-randomly seed and who chose it, the JUnit path and who set
  it, the worker count seen, and the exit status. Written at configure and rewritten at the end, so a killed run
  still says its seed.

The seed: with pytest-randomly loaded and no seed on the command line (its option still `default`), the runner's
`SELDON_GATE_SEED` is set as `randomly_seed` before randomly configures (`tryfirst`), which is what
`--randomly-seed=<n>` would do, without failing a gate whose interpreter has no randomly (an unknown option is a
usage error). A command line that set a seed (or `last`) keeps it (`seed_source: gate_command`); `-p no:randomly` or
no randomly is `seed_source: randomly_not_loaded`, with no seed.

On configure the controller restores `PYTEST_ADDOPTS` to what it was before the runner added to it, drops this
module's own directory from `PYTHONPATH`, and drops the prefix, so a pytest a test starts (seldon's own tests run
pytest in scratch projects) neither loads this plugin nor writes into the gate's record. xdist workers start after
configure and so inherit the restored environment; they get the seed through randomly's own `workerinput`.

SEL-147: `PYTHONPATH` loses only the runner's entry. It was restored whole to the runner's saved value, which also
removed what the gate command itself had put there (seldon's puts the tree first), so every subprocess a test started
in another directory imported the installed seldon, not the branch's (SEL-136's red merge gate). Pinned by
tests/test_gate_pythonpath_is_absolute.py.
"""
from __future__ import annotations

import json
import os
import time

import pytest

PREFIX_ENV = "SELDON_GATE_RECORD_PREFIX"
SEED_ENV = "SELDON_GATE_SEED"
#: The value of `PYTEST_ADDOPTS` / `PYTHONPATH` before the runner changed them, or `UNSET` when there was none.
ORIG_ADDOPTS_ENV = "SELDON_GATE_ORIG_PYTEST_ADDOPTS"
ORIG_PYTHONPATH_ENV = "SELDON_GATE_ORIG_PYTHONPATH"
UNSET = "<seldon:unset>"
#: The worker name of a test run without xdist.
NO_XDIST_WORKER = "main"
#: The order of a test's reports; a row is written at its last.
_LAST_PHASE = "teardown"
#: The meta's key for the files with a deselected test.
DESELECTED = "deselected_files"


def _restore(name: str, saved_name: str) -> None:
    saved = os.environ.pop(saved_name, None)
    if saved is None:
        return
    if saved == UNSET:
        os.environ.pop(name, None)
    else:
        os.environ[name] = saved


def _drop_own_dir_from_pythonpath() -> None:
    """Remove the one `PYTHONPATH` entry the runner added (this module's scratch directory) and keep every other
    entry, including those the gate command added before or after it. When nothing else is left, `PYTHONPATH` goes
    back to what the runner saved (unset when it had none)."""
    saved = os.environ.get(ORIG_PYTHONPATH_ENV)
    if saved is None:
        return
    own = os.path.dirname(os.path.abspath(__file__))
    parts = os.environ.get("PYTHONPATH", "").split(os.pathsep)
    for i, p in enumerate(parts):
        if p and os.path.abspath(p) == own:
            del parts[i]
            break
    if any(parts):
        os.environ.pop(ORIG_PYTHONPATH_ENV, None)
        os.environ["PYTHONPATH"] = os.pathsep.join(parts)
    else:
        _restore("PYTHONPATH", ORIG_PYTHONPATH_ENV)


def _write_json(path: str, body: dict) -> None:
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(body, fh, indent=1, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


class Recorder:
    """The controller's per-test record: one order row per test, and the meta file."""

    def __init__(self, config, base: str, meta: dict):
        self.config = config
        self.base = base
        self.meta = meta
        self.order_path = f"{base}.order.jsonl"
        self.meta_path = f"{base}.meta.json"
        self._order = open(self.order_path, "a", encoding="utf-8")
        self._ordinals: dict = {}
        self._open: dict = {}
        self._deselected: set = set()
        _write_json(self.meta_path, self.meta)

    @staticmethod
    def _worker(report) -> str:
        node = getattr(report, "node", None)
        gateway = getattr(node, "gateway", None)
        return getattr(gateway, "id", None) or NO_XDIST_WORKER

    def pytest_sessionstart(self, session):
        # Every plugin has configured by now, so `randomly_seed` is the seed randomly resolved and will use.
        if self.meta["seed_source"] != "randomly_not_loaded":
            seed = getattr(self.config.option, "randomly_seed", None)
            self.meta["seed"] = seed if isinstance(seed, int) else None
        _write_json(self.meta_path, self.meta)

    def pytest_deselected(self, items):
        self._deselected.update(str(i.path) for i in items)

    def pytest_runtest_logreport(self, report):
        worker = self._worker(report)
        key = (worker, report.nodeid)
        row = self._open.get(key)
        if row is None:
            ordinal = self._ordinals.get(worker, 0) + 1
            self._ordinals[worker] = ordinal
            row = self._open[key] = {"nodeid": report.nodeid, "worker": worker, "ordinal": ordinal,
                                     "outcome": "passed", "duration": 0.0, "phases": {}}
        row["phases"][report.when] = round(report.duration or 0.0, 6)
        row["duration"] = round(row["duration"] + (report.duration or 0.0), 6)
        if report.failed:
            row["outcome"] = "failed" if report.when == "call" else "error"
        elif report.skipped and row["outcome"] == "passed":
            row["outcome"] = "skipped"
        if report.when == _LAST_PHASE:
            del self._open[key]
            # When the controller received the last report: under xdist, close to (not exactly) the test's end.
            row["ended_at"] = round(time.time(), 3)
            self._order.write(json.dumps(row, sort_keys=True) + "\n")
            self._order.flush()

    @pytest.hookimpl(trylast=True)
    def pytest_sessionfinish(self, session, exitstatus):
        self.meta["exitstatus"] = int(exitstatus)
        self.meta["workers"] = max(1, len(self._ordinals))
        self.meta["worker_ids"] = sorted(self._ordinals)
        self.meta["tests_recorded"] = sum(self._ordinals.values())
        self.meta[DESELECTED] = sorted(self._deselected)
        _write_json(self.meta_path, self.meta)

    def pytest_unconfigure(self, config):
        self._order.close()


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    if hasattr(config, "workerinput"):
        return  # an xdist worker: its reports reach the controller, which records them
    prefix = os.environ.get(PREFIX_ENV)
    if not prefix:
        return
    seed_env = os.environ.get(SEED_ENV)
    for name in (PREFIX_ENV, SEED_ENV):
        os.environ.pop(name, None)
    _restore("PYTEST_ADDOPTS", ORIG_ADDOPTS_ENV)
    _drop_own_dir_from_pythonpath()

    base = f"{prefix}.p{os.getpid()}"
    meta = {"pid": os.getpid(), "rootdir": str(config.rootpath), "args": list(config.invocation_params.args),
            "seed": None, "workers": None}
    if getattr(config.option, "xmlpath", None):
        meta["junit"] = {"path": os.path.abspath(config.option.xmlpath), "set_by": "gate_command"}
    else:
        config.option.xmlpath = f"{base}.junit.xml"
        meta["junit"] = {"path": config.option.xmlpath, "set_by": "runner"}
    if config.pluginmanager.hasplugin("randomly"):
        given = config.getoption("randomly_seed", default="default")
        if given == "default" and seed_env and seed_env.isdigit():
            config.option.randomly_seed = int(seed_env)
            meta["seed_source"] = "runner"
        else:
            meta["seed_source"] = "gate_command"
    else:
        meta["seed_source"] = "randomly_not_loaded"
    config.pluginmanager.register(Recorder(config, base, meta), "seldon_gate_recorder_session")
