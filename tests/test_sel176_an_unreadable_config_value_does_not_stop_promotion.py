"""SEL-176 (AD-037-R32): a `dispatch:` value the running release cannot read does not stop seldon's own pass from
promoting the release that can.

The two observed forms, both merged with the code that reads them while an older release was running:

* 2026-12-07 02:42Z (SEL-171): a value the running release does not accept for a key it knows
  (`dispatch.gate.coverage_map` not `none`); three passes ended rc=1.
* 2026-12-07 06:13Z (SEL-175): a key the running release does not know under a closed block
  (`dispatch.gate.coverage_map.record`); two passes ended rc=1.

Both raised `DispatchConfigError` in `load_dispatch_config`, which `dispatch once` called before its release step, so
the pass never reached the promotion that would have ended it, and wrote a traceback and no event. The hypothesis
(AD-037 ADDENDUM 13): with such a value, the next pass promotes the newer release and ends 0, recording one
`dispatch_config_unreadable` event that names the key and the release; the pass after it runs the new release, which
reads the configuration. A pass that has no newer release to promote still ends rc=1, so a configuration that no
release can read stays loud.

The scratch project is its own "seldon checkout" (`release.source_checkout` points at it) holding a `seldon/`
package commit newer than `current`; the releases home is a temporary directory; the smoke is replaced by one that
passes (its own behaviour is SEL-114's tests'), and everything else of the promotion is the real code.
"""
from __future__ import annotations

import functools
import json
import os
import stat
from pathlib import Path

import pytest
import yaml

from tests.dispatch_scaffold import git, make_project, run_cli

#: The messages the running releases printed, verbatim from `logs/seldon_dispatch.log` (SEL-174 ADDENDUM 02 and
#: SEL-176 ADDENDUM 01).
FIRST_MESSAGE = "dispatch.gate.coverage_map must be one of ['none']"
SECOND_MESSAGE = ("dispatch.gate.coverage_map: unknown key(s) ['record'], missing key(s) []; the keys are ['table', "
                  "'copies', 'forced', 'source_readers', 'max_age_s'] and each is required (AD-034-R30 as amended)")

#: The two forms, planted in the scratch project's `seldon.yaml`: (dotted path to set, value, key the event names).
FORMS = {
    "value_of_a_known_key": (("gate", "coverage_map"), "sel176_a_value_only_the_newer_release_reads",
                             "dispatch.gate.coverage_map"),
    "unknown_key_in_a_closed_block": (("stations", "sel176_a_key_only_the_newer_release_knows"), 600,
                                      "dispatch.stations.sel176_a_key_only_the_newer_release_knows"),
}


def _writable(path: Path) -> None:
    for root, _dirs, files in os.walk(path):
        os.chmod(root, os.stat(root).st_mode | stat.S_IWUSR)
        for name in files:
            p = os.path.join(root, name)
            if not os.path.islink(p):
                os.chmod(p, os.stat(p).st_mode | stat.S_IWUSR)


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "releases"
    monkeypatch.setenv("SELDON_RELEASES_HOME", str(h))
    yield h
    if h.exists():
        _writable(h)


def _ok_smoke(root, sha, repos):
    return {"ok": True, "repository": None, "last_line": None, "exit_code": 0, "ran": [], "skipped": []}


def _plant(p: Path, form: str) -> str:
    """Commit `seldon.yaml` with the form's value (as SEL-171's and SEL-175's merges did) and return the key."""
    path, value, key = FORMS[form]
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    node = cfg["dispatch"]
    for part in path[:-1]:
        node = node.setdefault(part, {})
    node[path[-1]] = value
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    git(p, "add", "seldon.yaml")
    git(p, "commit", "-q", "-m", f"merge: code and a {form} together")
    return key


def _seldon_checkout(p: Path, monkeypatch) -> str:
    """Make the scratch project seldon's own checkout with a package commit newer than `current`; return its sha."""
    from seldon import release as REL
    from seldon.commands import release as RC
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["release"] = {"keep": 3}
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    (p / "seldon").mkdir()
    # SEL-172: a module, not `seldon/__init__.py`. Any file under `seldon/` is a package commit (`REL.PACKAGE_PATHS`).
    # A regular package here was the first `seldon` the scratch project's git hooks found (`python -m seldon` puts
    # their cwd first). Its missing submodules (`__main__`, `cli`, ...) then came from the editable install's finder,
    # which maps them to the primary checkout whatever the package's `__path__` says, so every commit after this one
    # ran main's hook code. A directory without `__init__.py` is only a namespace portion: the tree's regular package
    # wins.
    (p / "seldon" / "sel176_newer_release.py").write_text("SEL176 = 'the newer release'\n", encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "the newer package commit")
    sha = git(p, "rev-parse", "HEAD").stdout.strip()
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: p)
    monkeypatch.delenv(REL.UNPINNED_ENV, raising=False)
    monkeypatch.setattr(RC, "promote_if_due", functools.partial(RC.promote_if_due, smoke_fn=_ok_smoke))
    # The registered list (a `prior_art:` block the scaffold's commit gate would hold to its full form) is empty.
    monkeypatch.setattr(RC, "registered_repositories", lambda checkout: {})
    return sha


def _events(p: Path, event_type: str) -> list:
    from seldon.core.events import read_events
    return [e["payload"] for e in read_events(p) if e["event_type"] == event_type]


def _last_pass(p: Path) -> dict:
    from seldon.core import dispatch as D
    lease_file = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]["lease_file"]
    return D.read_last_pass(p, {"lease_file": lease_file}) or {}


# ======================================================================================== the key the event names

def test_the_key_is_named_in_both_observed_messages():
    from seldon.core import dispatch as D
    assert D.unreadable_keys(FIRST_MESSAGE) == ["dispatch.gate.coverage_map"]
    assert D.unreadable_keys(SECOND_MESSAGE) == ["dispatch.gate.coverage_map.record"]
    assert D.unreadable_keys("seldon.yaml dispatch block missing 'branch'") == ["dispatch.branch"]
    assert D.unreadable_keys("something no reader can place") == ["dispatch"]


# ============================================================================================= the hypothesis

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("form", sorted(FORMS))
def test_the_pass_promotes_the_newer_release_and_the_pass_after_it_reads_the_configuration(
        tmp_path, home, monkeypatch, form):
    from seldon import release as REL
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    p = make_project(tmp_path)
    sha = _seldon_checkout(p, monkeypatch)
    key = _plant(p, form)
    with pytest.raises(D.DispatchConfigError):                     # the running release cannot read it
        D.load_dispatch_config(p)

    first = run_cli(p, dispatch_group, ["once"])
    assert first.exit_code == 0, first.output
    assert REL.current(home).name == sha, "the pass did not promote the newer release"
    unreadable = _events(p, D.EVENT_CONFIG_UNREADABLE)
    assert len(unreadable) == 1 and unreadable[0]["key"] == key, unreadable
    assert unreadable[0]["release"] == "live checkout" and unreadable[0]["release_sha"] is None
    assert [e["to"] for e in _events(p, REL.EVENT_RELEASE_PROMOTED)] == [sha]
    lines = [ln for ln in first.output.splitlines() if "cannot read the configuration" in ln]
    assert len(lines) == 1 and key in lines[0] and "live checkout" in lines[0], first.output
    assert "release: promoted" in first.output
    assert _last_pass(p)["outcome_detail"] == D.CONFIG_UNREADABLE_DETAIL

    # The pass after it starts through the console script on `current` (AD-037-R26), the release that reads the
    # value. In this process that release's loader is stood in for by one that accepts the planted value.
    real = D.load_dispatch_config

    def newer_loader(project_dir, config=None):
        config = yaml.safe_load((Path(project_dir) / "seldon.yaml").read_text(encoding="utf-8")) \
            if config is None else config
        config = json.loads(json.dumps(config))
        path = FORMS[form][0]
        node = config["dispatch"]
        for part in path[:-1]:
            node = node[part]
        del node[path[-1]]
        return real(project_dir, config)
    monkeypatch.setattr(D, "load_dispatch_config", newer_loader)
    second = run_cli(p, dispatch_group, ["once"])
    assert second.exit_code == 0, second.output
    assert "cannot read the configuration" not in second.output
    assert "configuration is readable again" in second.output
    assert len(_events(p, D.EVENT_CONFIG_UNREADABLE)) == 1


# ===================================================================================== what still fails loudly

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_with_no_newer_release_the_pass_still_ends_rc1_and_the_condition_is_recorded_once(tmp_path, home,
                                                                                         monkeypatch):
    """The planted control: a value no release can read (the newest package commit is already `current`)."""
    from seldon import release as REL
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    p = make_project(tmp_path)
    sha = _seldon_checkout(p, monkeypatch)
    from seldon.commands import release as RC
    RC.promote_if_due(p, "main", home, lambda t, q: None, lambda q: None, lambda s: False)
    assert REL.current(home).name == sha
    key = _plant(p, "unknown_key_in_a_closed_block")
    for _ in range(2):
        with pytest.raises(D.DispatchConfigError):
            run_cli(p, dispatch_group, ["once"])
    unreadable = _events(p, D.EVENT_CONFIG_UNREADABLE)
    assert [u["key"] for u in unreadable] == [key], "a standing condition is recorded once, not once per pass"
    assert _events(p, REL.EVENT_RELEASE_PROMOTED) == []


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_consumer_pass_promotes_nothing_and_still_names_the_key_and_the_release(tmp_path, home, monkeypatch):
    """A consumer that sets a value before its release reads it: only seldon's own pass promotes (AD-037-R27)."""
    from seldon import release as REL
    from seldon.commands import release as RC
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    p = make_project(tmp_path)
    monkeypatch.setattr(REL, "source_checkout", lambda root=None: tmp_path / "seldon-elsewhere")
    monkeypatch.setattr(RC, "promote_if_due", lambda *a, **k: pytest.fail("only seldon's own pass promotes"))
    key = _plant(p, "value_of_a_known_key")
    with pytest.raises(D.DispatchConfigError):
        run_cli(p, dispatch_group, ["once"])
    assert [u["key"] for u in _events(p, D.EVENT_CONFIG_UNREADABLE)] == [key]


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("off", ["stop_file", "disabled"])
def test_the_kill_switch_is_read_and_nothing_is_promoted_while_it_is_on(tmp_path, home, monkeypatch, off):
    from seldon import release as REL
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    p = make_project(tmp_path)
    _seldon_checkout(p, monkeypatch)
    if off == "stop_file":
        (p / ".seldon").mkdir(exist_ok=True)
        (p / ".seldon" / "DISPATCH_STOP").write_text("", encoding="utf-8")
    else:
        cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
        cfg["dispatch"]["enabled"] = False
        (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    _plant(p, "value_of_a_known_key")
    with pytest.raises(D.DispatchConfigError):
        run_cli(p, dispatch_group, ["once"])
    assert REL.current(home) is None
    assert _events(p, REL.EVENT_RELEASE_PROMOTED) == []


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_dry_run_records_and_promotes_nothing(tmp_path, home, monkeypatch):
    from seldon import release as REL
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    p = make_project(tmp_path)
    _seldon_checkout(p, monkeypatch)
    _plant(p, "value_of_a_known_key")
    with pytest.raises(D.DispatchConfigError):
        run_cli(p, dispatch_group, ["once", "--dry-run"])
    assert REL.current(home) is None
    assert _events(p, D.EVENT_CONFIG_UNREADABLE) == []


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_record_the_store_cannot_take_does_not_stop_the_promotion(tmp_path, home, monkeypatch):
    """Seen in the replay's first run: a clone without `refs/seldon/events` raised at the record and the pass never
    promoted. The record's failure is printed, the promotion runs, and the next pass tries the record again."""
    from seldon import release as REL
    from seldon.commands import dispatch as S
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    p = make_project(tmp_path)
    sha = _seldon_checkout(p, monkeypatch)
    _plant(p, "value_of_a_known_key")
    real_emit = S._emit

    def failing_emit(project_dir, session_id, event_type, payload):
        if event_type == D.EVENT_CONFIG_UNREADABLE:
            raise OSError("the store is not there")
        return real_emit(project_dir, session_id, event_type, payload)
    monkeypatch.setattr(S, "_emit", failing_emit)
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert f"{D.EVENT_CONFIG_UNREADABLE} record NOT written" in res.output
    assert REL.current(home).name == sha
    assert not (p / ".seldon" / D.CONFIG_UNREADABLE_STATE_FILE).exists(), "the next pass must try the record again"
