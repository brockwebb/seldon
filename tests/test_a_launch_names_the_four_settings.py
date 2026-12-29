"""What a launch says about the four behaviours the vendor's pages name (SEL-361, AD-035 ADDENDUM 05).

The Stop hook's cap, the account's model fallback, a prompt nobody answers, and fast mode. The readings behind each
choice are in docs/evidence/launch_settings/readings.md.
"""
import json
from types import SimpleNamespace

from seldon import models as M
from seldon.commands import dispatch as S
from seldon.commands.dispatch import dispatch_group
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, write_stub

FALLBACK_OFF = "CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK"
CFG = {"permission_mode": "bypassPermissions"}


def test_every_role_launches_with_the_account_fallback_off():
    for role in M.role_names():
        assert M.launch_spec(role)["env"][FALLBACK_OFF] == "1", role


def test_a_task_that_names_a_model_id_launches_with_the_account_fallback_off():
    assert M.launch_spec_for(M.lock_ids()["fable"])["env"][FALLBACK_OFF] == "1"


def test_the_probe_that_writes_the_lock_cannot_be_moved_to_another_model():
    """`probe_env` drops every `CLAUDE_CODE_*` name, so the switch is put back after the scrub."""
    env = M.probe_env({FALLBACK_OFF: "0", "CLAUDE_CODE_SESSION_ID": "x", "PATH": "/bin"})
    assert env == {FALLBACK_OFF: "1", "PATH": "/bin"}


def test_the_paper_audit_launches_with_the_account_fallback_off(monkeypatch):
    from seldon.paper import audit_dispatch as A
    monkeypatch.setenv(FALLBACK_OFF, "0")
    seen = {}

    def run(cmd, **kw):
        seen.update(kw["env"])
        served = cmd[cmd.index("--model") + 1]
        return SimpleNamespace(returncode=0, stderr="", stdout=json.dumps(
            {"type": "result", "result": "ok", "usage": {"output_tokens": 1}, "modelUsage": {served: {"outputTokens": 1}}}))

    monkeypatch.setattr(A.subprocess, "run", run)
    assert A._dispatch_claude_cli("p", None) == "ok"
    assert seen[FALLBACK_OFF] == "1"


def test_nobody_is_asked_and_the_permission_mode_stands():
    cmd = S._launch_cmd(CFG, "p", M.launch_spec("primary"), worktree=True)
    assert cmd[cmd.index("--permission-prompts") + 1] == "none"
    assert cmd[cmd.index("--permission-mode") + 1] == "bypassPermissions"
    assert cmd[-1] == "--worktree", "nothing may follow the flag whose value is optional"


def test_a_launch_never_opts_in_to_fast_mode_and_leaves_the_clis_cap_alone(tmp_path):
    """Both are left as they are: a `-p` session gets fast mode only from its own `--settings`, and LOOP-001 withdrew
    the cap's variable."""
    spec = M.launch_spec("primary")
    cmd = S._launch_cmd(CFG, "p", spec, settings={"worktree": {"baseRef": "head"}})
    assert "fastMode" not in json.loads(cmd[cmd.index("--settings") + 1])
    assert not any("STOP_HOOK_BLOCK_CAP" in k or "FAST_MODE" in k for k in S._worktree_env(tmp_path, spec, {"stations": {}}))


def _one_task(tmp_path, neo4j_driver, monkeypatch, stub):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    p = make_project(tmp_path)
    add_task(p, "t1")
    write_stub(p, {"t1": stub})
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "t1", "2026-09-15T00:00:01Z")
    res = run_cli(p, dispatch_group, ["once"])
    events = [json.loads(x) for x in (p / "seldon_events.jsonl").read_text().splitlines() if x]
    return res, events


def test_a_dispatched_session_runs_with_the_fallback_off_whatever_the_machine_says(
        tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    monkeypatch.setenv(FALLBACK_OFF, "0")
    seen = tmp_path / "env.json"
    _one_task(tmp_path, neo4j_driver, monkeypatch,
              {"complete": True, "dump_env": str(seen), "dump_env_prefix": "CLAUDE_CODE_DISABLE_MODEL"})
    assert json.loads(seen.read_text()) == {FALLBACK_OFF: "1"}


#: The end of a real stream: CLI 2.1.358 asked for a model the vendor does not serve this account (SEL-361's probe).
REFUSED = [
    {"type": "assistant", "error": "model_not_found", "parent_tool_use_id": None,
     "message": {"model": "<synthetic>", "role": "assistant", "content": [
         {"type": "text", "text": "There's an issue with the selected model (claude-opus-5-5). It may not exist or you "
                                  "may not have access to it. Run --model to pick a different model."}]}},
    {"type": "result", "subtype": "success", "is_error": True, "api_error_status": 404, "terminal_reason": "api_error",
     "usage": {"output_tokens": 0}, "modelUsage": {}}]


def test_a_finish_names_the_model_the_vendor_refused(tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    tail = tmp_path / "refused.jsonl"
    tail.write_text("\n".join(json.dumps(x) for x in REFUSED))
    res, events = _one_task(tmp_path, neo4j_driver, monkeypatch, {"result": False, "tail": str(tail), "exit": 1})
    fin = [e["payload"] for e in events if e["event_type"] == "dispatch_finished"][-1]
    asked = fin["model_receipt"]["requested"]
    assert fin["outcome"] == "session_failed" and fin["ok"] is False
    assert fin["model_receipt"]["served"] is None
    assert fin["model_receipt"]["refused"] == {"model": asked, "status": 404}
    kept = [e["payload"] for e in events if e["event_type"] == "worktree_kept"][-1]
    assert kept["reason"] == f"session_failed: model_unavailable: the vendor refused {asked} (404); no other model was used"
    assert task_states(neo4j_driver)["t1"] == "blocked"


def test_a_session_whose_model_answered_has_no_refusal_in_its_receipt(tmp_path):
    log = tmp_path / "l.log"
    served = {"type": "assistant", "parent_tool_use_id": None, "message": {"model": "m", "content": []}}
    done = {"type": "result", "usage": {"output_tokens": 1}, "modelUsage": {"m": {"outputTokens": 1}}}
    log.write_text("\n".join(json.dumps(x) for x in [REFUSED[0], served, done]))
    spec = {"model": "m", "effort": "medium", "role": "primary", "cli_version": "v", "resolved_on": "d"}
    got = S._model_receipt(log, 0, spec)
    assert got["ok"] is True and "refused" not in got
