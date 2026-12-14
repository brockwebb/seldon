"""SEL-254 (filing 531b869c, factory OODA-421): a key under a name seldon does not list is not inherited by a dispatched
session unless the project declares it.

`cc_tasks/2026-12-14_SEL-254_filing_531b869c_is_answered_a_key_under_a_name_seldon_does_not_list_is_not_inherited_by_a_
dispatched_session.md`. Before: `_run` built the session's environment from the dispatcher's own, which
`load_project_config` had loaded the project's `.env` into, and dropped only `API_KEY_VARS` (`ANTHROPIC_API_KEY`,
`ANTHROPIC_AUTH_TOKEN`), so icsp_notebook's `FSSKG_ANTHROPIC_API_KEY` reached ICSP-021's and ICSP-022's sessions.
After (`docs/evidence/key_under_another_name/decision.md`, sudoers(5) `env_reset` + `env_keep`): every name the
project's `.env` sets, and every name in the environment that matches `dispatch.session_env_withhold`, is withheld from
the session unless `dispatch.session_env_keep` names it. `API_KEY_VARS` stay refused and stripped, and cannot be kept.

Scratch projects only: no database, no model call. The planted text is no key; every test asserts it is in no output.
"""
from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_ooda as OODA
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D

#: Planted in every `.env` and environment here. It must never be printed, logged or returned.
PLANTED = "PLANTED-sel254-value-not-a-key"
ICSP_NAME = "FSSKG_ANTHROPIC_API_KEY"
#: slosh-pipe's `.env` spells its key this way (names-only survey, `docs/evidence/key_under_another_name/survey.md`):
#: no pattern a denylist would write matches it, which is why the `.env` layer is an allowlist.
MISSPELLED = "ANTRHOPIC_KEY"
#: A key-shaped name in the dispatcher's own environment that no `.env` set (a hand-run pass from a shell).
SHELL_NAME = "OTHER_ANTHROPIC_SECRET_TOKEN"


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for name in (*D.API_KEY_VARS, ICSP_NAME, MISSPELLED, SHELL_NAME, "NEO4J_PASSWORD"):
        monkeypatch.delenv(name, raising=False)


def _block(**extra) -> dict:
    return {"enabled": True, "branch": "main", "standing_band_ref": "controls.yaml#spend.daily_tokens",
            "poll_interval_s": 300, "permission_mode": "bypassPermissions",
            "stop_file": ".seldon/DISPATCH_STOP", "log_dir": "logs/dispatch",
            "lease_file": ".seldon/dispatch.lock", **extra}


def _project(tmp_path: Path, env_text: str) -> Path:
    p = tmp_path / "proj"
    p.mkdir()
    (p / ".env").write_text(env_text, encoding="utf-8")
    return p


# ------------------------------------------------------------------------------------------------ the configuration

def test_the_keep_list_is_empty_and_the_withhold_patterns_are_seldons_unless_the_project_declares_them(tmp_path):
    cfg = D.load_dispatch_config(tmp_path, {"dispatch": _block()})
    assert cfg[D.SESSION_ENV_KEEP_KEY] == []
    assert cfg[D.SESSION_ENV_WITHHOLD_KEY] == list(D.SESSION_ENV_WITHHOLD_DEFAULT)
    cfg = D.load_dispatch_config(tmp_path, {"dispatch": _block(session_env_keep=[ICSP_NAME])})
    assert cfg[D.SESSION_ENV_KEEP_KEY] == [ICSP_NAME]


@pytest.mark.parametrize("keep", [["ANTHROPIC_API_KEY"], ["ANTHROPIC_AUTH_TOKEN"], ["not a name"], [""], "NEO4J",
                                  [3]])
def test_a_keep_list_that_names_a_refused_key_or_no_name_refuses_at_load(tmp_path, keep):
    with pytest.raises(D.DispatchConfigError, match="session_env_keep"):
        D.load_dispatch_config(tmp_path, {"dispatch": _block(session_env_keep=keep)})


@pytest.mark.parametrize("patterns", [["("], "ANTHROPIC", [""], [7]])
def test_a_withhold_pattern_that_does_not_compile_refuses_at_load(tmp_path, patterns):
    with pytest.raises(D.DispatchConfigError, match="session_env_withhold"):
        D.load_dispatch_config(tmp_path, {"dispatch": _block(session_env_withhold=patterns)})


def test_seldons_own_config_loads_and_keeps_only_what_its_sessions_need():
    root = Path(__file__).resolve().parents[1]
    cfg = D.load_dispatch_config(root, yaml.safe_load((root / "seldon.yaml").read_text(encoding="utf-8")))
    assert not set(cfg[D.SESSION_ENV_KEEP_KEY]) & set(D.API_KEY_VARS)
    assert not [n for n in cfg[D.SESSION_ENV_KEEP_KEY] if "ANTHROPIC" in n.upper()]


# ------------------------------------------------------------------------------------------------ the reading

def test_every_env_file_name_and_every_key_shaped_name_is_withheld_unless_kept(tmp_path):
    p = _project(tmp_path, f"{ICSP_NAME}={PLANTED}\n{MISSPELLED}={PLANTED}\nNEO4J_PASSWORD={PLANTED}\n"
                           f"EMPTY_ONE=\n")
    environ = {ICSP_NAME: PLANTED, MISSPELLED: PLANTED, "NEO4J_PASSWORD": PLANTED, "EMPTY_ONE": "",
               SHELL_NAME: PLANTED, "PATH": "/usr/bin", "HOME": "/h"}
    got = D.session_env_withheld(environ, p, keep=["NEO4J_PASSWORD"],
                                 withhold=D.compile_withhold(D.SESSION_ENV_WITHHOLD_DEFAULT))
    assert got["withheld"] == sorted([ICSP_NAME, MISSPELLED, "EMPTY_ONE", SHELL_NAME])
    assert got["kept"] == ["NEO4J_PASSWORD"]
    assert PLANTED not in json.dumps(got)


def test_a_project_with_no_env_file_withholds_only_key_shaped_names(tmp_path):
    p = tmp_path / "bare"
    p.mkdir()
    got = D.session_env_withheld({SHELL_NAME: PLANTED, "PATH": "/usr/bin"}, p, keep=[],
                                 withhold=D.compile_withhold(D.SESSION_ENV_WITHHOLD_DEFAULT))
    assert got == {"withheld": [SHELL_NAME], "kept": []}


def test_the_default_patterns_leave_the_model_lock_ids_and_the_oauth_token_alone(tmp_path):
    p = tmp_path / "bare"
    p.mkdir()
    names = ["ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "CLAUDE_CODE_OAUTH_TOKEN",
             "ANTHROPIC_BASE_URL"]
    got = D.session_env_withheld({n: "x" for n in names}, p, keep=[],
                                 withhold=D.compile_withhold(D.SESSION_ENV_WITHHOLD_DEFAULT))
    assert got["withheld"] == []


def test_the_existing_api_key_refusal_is_unchanged():
    assert D.API_KEY_VARS == ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
    assert D.api_key_present({"ANTHROPIC_API_KEY": PLANTED}) == "ANTHROPIC_API_KEY"
    assert D.api_key_present({"ANTHROPIC_AUTH_TOKEN": PLANTED}) == "ANTHROPIC_AUTH_TOKEN"
    # A project-named key does not refuse the pass: it is withheld from the session instead (the decision, section 3).
    assert D.api_key_present({ICSP_NAME: PLANTED}) is None


# ------------------------------------------------------------------------------------------------ the launch itself

_PRINT_NAMES = ("import json, os, sys; open(sys.argv[1], 'w').write(json.dumps(sorted(os.environ)))")


def _launch(tmp_path: Path, monkeypatch, env_keep, environ: dict) -> tuple[list, str]:
    p = _project(tmp_path, f"{ICSP_NAME}={PLANTED}\nNEO4J_PASSWORD={PLANTED}\n")
    for k, v in environ.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(S, "_read_egress", lambda *a, **k: [])
    out = tmp_path / "names.json"
    log = tmp_path / "session.log"
    code = S._run([sys.executable, "-c", _PRINT_NAMES, str(out)], p, log, "child-sel254",
                  extra_env={"ANTHROPIC_DEFAULT_OPUS_MODEL": "m"}, env_keep=env_keep)
    assert code == 0
    return json.loads(out.read_text(encoding="utf-8")), log.read_text(encoding="utf-8")


def test_a_session_launched_in_a_project_whose_env_sets_a_key_under_another_name_lacks_it(tmp_path, monkeypatch):
    names, log = _launch(tmp_path, monkeypatch, [],
                         {ICSP_NAME: PLANTED, "NEO4J_PASSWORD": PLANTED, SHELL_NAME: PLANTED})
    assert ICSP_NAME not in names and SHELL_NAME not in names and "NEO4J_PASSWORD" not in names
    assert "PATH" in names and "ANTHROPIC_DEFAULT_OPUS_MODEL" in names and "SELDON_SESSION_ID" in names
    assert ICSP_NAME in log and SHELL_NAME in log          # the log names what was withheld ...
    assert PLANTED not in log                               # ... and never a value


def test_a_name_the_project_declares_is_passed_on_purpose(tmp_path, monkeypatch):
    names, log = _launch(tmp_path, monkeypatch, ["NEO4J_PASSWORD", ICSP_NAME],
                         {ICSP_NAME: PLANTED, "NEO4J_PASSWORD": PLANTED})
    assert ICSP_NAME in names and "NEO4J_PASSWORD" in names
    assert "session_env_keep" in log and PLANTED not in log


def test_an_api_key_var_is_stripped_even_if_a_keep_list_got_past_the_loader(tmp_path, monkeypatch):
    names, log = _launch(tmp_path, monkeypatch, ["ANTHROPIC_API_KEY"], {"ANTHROPIC_API_KEY": PLANTED})
    assert "ANTHROPIC_API_KEY" not in names and PLANTED not in log


# ------------------------------------------------------------------------------------------------ the callers

def test_every_launcher_passes_the_projects_keep_list(tmp_path, monkeypatch):
    """The supervisor's launch is driven (its collaborators replaced, the REVIEW-003 F-05 harness); the serial pass's
    and the OODA's launches are read for the keyword, since driving either needs a claimed task and a database."""
    project = tmp_path
    (project / "cc_tasks").mkdir()
    rel = "cc_tasks/2026-12-14_x.md"
    (project / rel).write_text("# x\n**Network:** none\n", encoding="utf-8")
    cfg = {"log_dir": "logs/dispatch", "lease_dir": ".seldon/leases", "poll_interval_s": 5, "worktree_links": [],
           D.SESSION_ENV_KEEP_KEY: ["NEO4J_PASSWORD"]}
    (project / "logs" / "dispatch").mkdir(parents=True)
    lease_path = D.worktree_lease_path(project, cfg, "2026-12-14_x")
    lease_path.parent.mkdir(parents=True)
    lease_path.write_text(json.dumps({"holder": 1, "supervising": True}) + "\n", encoding="utf-8")
    seen = {}

    def fake_run(cmd, cwd, log_path, child, **kw):
        seen["env_keep"] = kw.get("env_keep")
        return 0

    monkeypatch.setattr(D, "config_path", lambda p, rel_: Path(p) / rel_)
    monkeypatch.setattr(D, "parse_headers", lambda text: {D.HEADER_NETWORK: "none"})
    monkeypatch.setattr(D, "parse_network", lambda value: {"hosts": []})
    monkeypatch.setattr(S, "_launch_cmd", lambda *a, **k: ["claude"])
    monkeypatch.setattr(S, "_session_settings", lambda *a, **k: None)
    monkeypatch.setattr(S, "_worktree_env", lambda *a, **k: {})
    monkeypatch.setattr(S, "_hive_env", lambda *a, **k: {})
    monkeypatch.setattr(S, "_log_offset", lambda *a, **k: 0)
    monkeypatch.setattr(S, "_run", fake_run)
    monkeypatch.setattr(W, "worktree_prompt", lambda *a, **k: "prompt")
    monkeypatch.setattr(W, "resume_prompt", lambda prompt, plan: prompt)
    monkeypatch.setattr(W, "SUPERVISOR_INSPECTOR", lambda *a, **k: None)
    monkeypatch.setattr(W, "finish_session", lambda *a, **k: None)
    extra = {"stem": "2026-12-14_x", "source_file": rel, "model_spec": {}, "child_session_id": "c",
             "worktree_task": "t"}
    W._supervise(project, {}, None, None, {}, "s", cfg, "t", extra)
    assert seen["env_keep"] == ["NEO4J_PASSWORD"]

    assert "env_keep=" in inspect.getsource(S._launch_inplace)
    assert "env_keep=" in inspect.getsource(OODA)
