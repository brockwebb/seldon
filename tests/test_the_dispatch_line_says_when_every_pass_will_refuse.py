"""SEL-248 (DIAG-011 conditions 1 and 2): `seldon go`, `seldon dispatch adopt` and `seldon project new --dispatch` say,
in one line, that every pass of this project's dispatcher refuses and why, whenever that is so.

`cc_tasks/2026-12-13_SEL-248_seldon_go_and_adoption_say_when_every_pass_will_refuse_the_on_off_read.md`. Before:
`dispatch_state` read four things (the block loads, `enabled`, no stop file, the launchd job loaded) and answered
`on` for icsp_notebook while a key line in its `.env` refused every pass (2026-12-13, six passes), as it had for
hazbrief-mcp for 17.2 h (2026-10-31). After: a key NAME set by the project's `.env` (read with python-dotenv, the parser
`load_project_config` uses, never from the caller's environment), or a `dispatcher:` streak whose alarm has rung,
answers `off` with the line `every_pass_refuses_line` builds. The line is a sensor: nothing refuses on it.

Scratch projects only: no database (except the one `project new` test, which needs `seldon init`'s), no model call.
The planted text is no key, and every test asserts it appears in no output.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.core import dispatch as D
from tests.test_sel010r2_ooda_gate_and_adopt import PROJECT_YAML, adoptee, kit  # noqa: F401  (fixtures)

#: Planted in every `.env` and every environment here. It must never be printed, written or returned.
PLANTED = "PLANTED-sel248-value-not-a-key"
VAR = "ANTHROPIC_API_KEY"
LABEL = "com.example.sel248-dispatch"


@pytest.fixture(autouse=True)
def _no_key_leaks_into_other_tests(monkeypatch):
    """`project new` and adopt may load a planted `.env` into this process (`load_project_config`); no other test may
    see it, and no streak path override from the caller may redirect the record these tests write."""
    for name in D.API_KEY_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv(D.STUCK_STATE_ENV, raising=False)
    yield
    for name in D.API_KEY_VARS:
        os.environ.pop(name, None)


def _project(tmp_path: Path, *, enabled: bool = True) -> Path:
    p = tmp_path / "proj"
    p.mkdir(parents=True)
    doc = {
        "event_store": {"path": "seldon_events.jsonl"},
        "project": {"domain": "research", "name": "t", "slug": "t"},
        "dispatch": {"enabled": enabled, "branch": "main", "launchd_label": LABEL,
                     "standing_band_ref": "controls.yaml#spend.daily_tokens",
                     "poll_interval_s": 300, "permission_mode": "bypassPermissions",
                     "stop_file": ".seldon/DISPATCH_STOP", "log_dir": "logs/dispatch",
                     "lease_file": ".seldon/dispatch.lock"},
    }
    (p / "seldon.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    (p / "controls.yaml").write_text(yaml.safe_dump({"spend": {"daily_tokens": 1_000_000}}), encoding="utf-8")
    return p


def _plant_env(p: Path, text: str | None = None) -> Path:
    path = p / ".env"
    path.write_text(text if text is not None else f"NEO4J_USER=neo4j\n{VAR}={PLANTED}\n", encoding="utf-8")
    return path


def _plant_streak(p: Path, entries: dict) -> Path:
    path = p / ".seldon" / D.STUCK_STATE_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, indent=1), encoding="utf-8")
    return path


#: icsp_notebook's streak as OODA-409 read it at 2026-12-13T19:38:15Z (DIAG-011 evidence section 1).
ICSP_STREAK = {"dispatcher:api_key_present": {"criterion": "api_key_present", "passes": 5, "notified": True,
                                              "first_seen": "2026-12-13T19:14:29Z",
                                              "notified_at": "2026-12-13T19:14:29Z", "identity": VAR}}


def _state(p: Path) -> dict:
    st = D.dispatch_state(p, loaded=lambda label: True)
    assert PLANTED not in json.dumps(st)
    return st


ON_WHY = f"enabled, launchd job {LABEL} loaded"


# ══════════════════════════════════════════════════════════════════════════════
# The reader: dispatch_state
# ══════════════════════════════════════════════════════════════════════════════

def test_a_key_name_in_env_with_no_streak_is_off_naming_the_variable_the_file_and_the_remedy(tmp_path):
    p = _project(tmp_path)
    env = _plant_env(p)
    st = _state(p)
    assert st["on"] is False
    assert st["why"].startswith(D.EVERY_PASS_REFUSES_PREFIX)
    assert VAR in st["why"] and str(env) in st["why"]
    assert D.api_key_remedy(VAR) in st["why"]
    # Read, never loaded: the reader leaves the process's environment as it found it.
    assert VAR not in os.environ


def test_the_auth_token_name_is_read_too(tmp_path):
    p = _project(tmp_path)
    _plant_env(p, f"ANTHROPIC_AUTH_TOKEN={PLANTED}\n")
    st = _state(p)
    assert st["on"] is False and "ANTHROPIC_AUTH_TOKEN" in st["why"]


def test_a_streak_whose_alarm_rang_with_no_key_in_env_is_off_naming_criterion_passes_and_first_seen(tmp_path):
    p = _project(tmp_path)
    path = _plant_streak(p, ICSP_STREAK)
    st = _state(p)
    assert st["on"] is False and st["why"].startswith(D.EVERY_PASS_REFUSES_PREFIX)
    for said in ("dispatcher:api_key_present", "5", "2026-12-13T19:14:29Z", str(path), D.api_key_remedy(VAR)):
        assert said in st["why"], said


def test_a_streak_with_its_own_remedy_says_that_remedy(tmp_path):
    p = _project(tmp_path)
    _plant_streak(p, {"dispatcher:control_failed": {"criterion": "control_failed", "passes": 3, "notified": True,
                                                    "first_seen": "2026-12-13T10:00:00Z", "identity": "fp",
                                                    "remedy": "fix the limit named"}})
    st = _state(p)
    assert st["on"] is False and "dispatcher:control_failed" in st["why"] and "fix the limit named" in st["why"]


def test_both_is_off_and_says_both_in_one_line(tmp_path):
    p = _project(tmp_path)
    env = _plant_env(p)
    _plant_streak(p, ICSP_STREAK)
    st = _state(p)
    assert st["on"] is False and "\n" not in st["why"]
    assert "dispatcher:api_key_present" in st["why"] and str(env) in st["why"]
    assert st["why"].count(D.EVERY_PASS_REFUSES_PREFIX) == 1


def test_neither_leaves_the_answer_as_the_four_reads_gave_it(tmp_path):
    p = _project(tmp_path)
    _plant_env(p, "NEO4J_USER=neo4j\nOTHER_API_KEY=x\n")
    assert _state(p) == {"on": True, "why": ON_WHY}


def test_a_key_in_the_callers_environment_only_does_not_change_the_answer(tmp_path, monkeypatch):
    """The wrapper unsets an inherited key before a pass (scripts/jobs/seldon_dispatch.sh line 24)."""
    p = _project(tmp_path)
    monkeypatch.setenv(VAR, PLANTED)
    assert _state(p) == {"on": True, "why": ON_WHY}


@pytest.mark.parametrize("text", [f"# {VAR}={PLANTED}\n", f"#{VAR}={PLANTED}\n", f"{VAR}=\n"])
def test_a_commented_or_empty_key_line_is_not_a_refusal(tmp_path, text):
    p = _project(tmp_path)
    _plant_env(p, text)
    assert _state(p) == {"on": True, "why": ON_WHY}


def test_an_exported_key_line_is_read_as_dotenv_reads_it(tmp_path):
    p = _project(tmp_path)
    _plant_env(p, f"export {VAR}={PLANTED}\n")
    assert _state(p)["on"] is False


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root reads a mode-000 file")
def test_an_unreadable_env_is_said_and_leaves_the_answer(tmp_path):
    p = _project(tmp_path)
    env = _plant_env(p)
    env.chmod(0)
    try:
        st = _state(p)
    finally:
        env.chmod(0o600)
    assert st["on"] is True
    assert st["why"].startswith(ON_WHY) and str(env) in st["why"] and "could not be read" in st["why"]


def test_an_unreadable_streak_record_is_said_and_leaves_the_answer(tmp_path):
    p = _project(tmp_path)
    path = p / ".seldon" / D.STUCK_STATE_FILE
    path.parent.mkdir(parents=True)
    path.write_text("{not json", encoding="utf-8")
    st = _state(p)
    assert st["on"] is True and st["why"].startswith(ON_WHY)
    assert str(path) in st["why"] and "could not be read" in st["why"]


def test_an_unreadable_streak_record_still_reads_the_env(tmp_path):
    p = _project(tmp_path)
    _plant_env(p)
    (p / ".seldon").mkdir()
    (p / ".seldon" / D.STUCK_STATE_FILE).write_text("{not json", encoding="utf-8")
    st = _state(p)
    assert st["on"] is False and VAR in st["why"] and "could not be read" in st["why"]


def test_a_streak_whose_alarm_has_not_rung_stays_on_and_is_named(tmp_path):
    """factory at 2026-12-13T20:23Z: `dispatcher:environment_in_flight`, passes 1, a wait that clears by itself. The
    task launches without a pasted line once it does, so the answer stays `on` (hypothesis.md, the decided reading)."""
    p = _project(tmp_path)
    _plant_streak(p, {"dispatcher:environment_in_flight": {"criterion": "environment_in_flight", "passes": 1,
                                                           "notified": False, "first_seen": "2026-12-13T20:20:39Z",
                                                           "identity": "{}"},
                      "0123abcd": {"criterion": "dirty_tree", "passes": 9, "notified": True,
                                   "first_seen": "2026-12-13T00:00:00Z"}})
    st = _state(p)
    assert st["on"] is True and st["why"].startswith(ON_WHY)
    assert "dispatcher:environment_in_flight" in st["why"] and "0123abcd" not in st["why"]


def test_the_four_reads_come_first(tmp_path):
    p = _project(tmp_path, enabled=False)
    _plant_env(p)
    assert _state(p) == {"on": False, "why": "dispatch.enabled is false"}


def test_the_line_has_one_builder_and_is_none_when_nothing_holds(tmp_path):
    p = _project(tmp_path)
    cfg = D.load_dispatch_config(p)
    assert D.every_pass_refuses_line(p, cfg) is None
    _plant_env(p)
    line = D.every_pass_refuses_line(p, cfg)
    assert line == _state(p)["why"]
    # The line holds whatever `enabled` says: adoption writes `enabled: false` and must still be told.
    q = _project(tmp_path / "q", enabled=False)
    _plant_env(q)
    assert D.every_pass_refuses_line(q, D.load_dispatch_config(q)).startswith(D.EVERY_PASS_REFUSES_PREFIX)


# ══════════════════════════════════════════════════════════════════════════════
# `seldon go`
# ══════════════════════════════════════════════════════════════════════════════

def test_seldon_go_says_off_with_the_line(tmp_path, monkeypatch):
    from seldon.commands.go import _get_dispatch_line
    p = _project(tmp_path)
    _plant_env(p)
    monkeypatch.setattr(D, "launchd_loaded", lambda label: True)
    line = _get_dispatch_line(str(p))
    assert line.startswith("**dispatch: off**") and D.EVERY_PASS_REFUSES_PREFIX in line and VAR in line
    assert PLANTED not in line


# ══════════════════════════════════════════════════════════════════════════════
# Adoption: a line before the numbered steps, never a refusal
# ══════════════════════════════════════════════════════════════════════════════

def _adopt(adoptee, kit, *extra):
    from seldon.commands.dispatch import dispatch_group
    return CliRunner().invoke(dispatch_group, ["adopt", "--project", str(adoptee), "--yes", *extra,
                                               "--standing-band-ref",
                                               os.path.relpath(kit / "controls.yaml", adoptee) + "#spend.daily_tokens"])


def test_adopt_prints_the_line_before_its_numbered_steps_and_does_not_refuse(adoptee, kit):
    _plant_env(adoptee)
    res = _adopt(adoptee, kit)
    assert res.exit_code == 0, res.output
    assert PLANTED not in res.output
    lines = res.output.splitlines()
    said = [i for i, ln in enumerate(lines) if ln.startswith(D.EVERY_PASS_REFUSES_PREFIX)]
    assert len(said) == 1 and VAR in lines[said[0]]
    assert said[0] < lines.index("next, in a shell, in this order:")
    assert (adoptee / ".env").read_text(encoding="utf-8").count(PLANTED) == 1   # the file is never edited


def test_adopt_dry_run_prints_the_line(adoptee, kit):
    _plant_env(adoptee)
    res = _adopt(adoptee, kit, "--dry-run")
    assert res.exit_code == 0, res.output
    assert any(ln.startswith(D.EVERY_PASS_REFUSES_PREFIX) for ln in res.output.splitlines())
    assert PLANTED not in res.output


def test_adopt_with_no_key_prints_no_line(adoptee, kit):
    _plant_env(adoptee, "NEO4J_USER=neo4j\n")
    res = _adopt(adoptee, kit, "--dry-run")
    assert res.exit_code == 0, res.output
    assert D.EVERY_PASS_REFUSES_PREFIX not in res.output


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_project_new_dispatch_prints_the_line_and_does_not_refuse(tmp_path, monkeypatch):
    from tests.test_sel019_project_new import KIT_YAML, FakeLaunchctl, _new
    from seldon.core import project_new as PN
    k = tmp_path / "kit"
    (k / "bin").mkdir(parents=True)
    (k / "seldon.yaml").write_text(KIT_YAML.format(agents=tmp_path / "LaunchAgents"), encoding="utf-8")
    (k / "controls.yaml").write_text(yaml.safe_dump({"spend": {"daily_tokens": 1_000_000}}), encoding="utf-8")
    monkeypatch.setattr(PN, "KIT_DIR", k)
    monkeypatch.setattr(PN, "launchctl", FakeLaunchctl())
    target = tmp_path / "newproj"
    target.mkdir()
    _plant_env(target)
    res = _new(target, "--dispatch")
    assert res.exit_code == 0, res.output
    assert PLANTED not in res.output
    said = [ln for ln in res.output.splitlines() if ln.strip().startswith(D.EVERY_PASS_REFUSES_PREFIX)]
    assert len(said) == 1 and VAR in said[0], res.output
