"""SEL-302 (factory's filing `ec971277`; AD-038-R44 as amended by ADDENDUM 33): a dispatched session stops only what it
started. The tool gate refuses `pkill`, `killall` and a `kill` fed by `pgrep` or `ps` unless the call itself is held to
the session's own processes, and the refusal prints a line that works.

**Nothing here is run.** Every command is text handed to the gate, which reads it and answers. No test may start one.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from seldon.cli import main
from seldon.commands import dispatch as S
from seldon.core import controls as C
from seldon.core import dispatch as D
from tests.dispatch_scaffold import make_project

#: The two calls on record: factory FAC-247's, which turned another task's gate red, and SEL-298's, which ended Neo4j.
RECORD_2026_12_04 = 'pkill -f "pytest -q -p no:cacheprovider"'
RECORD_2026_12_25 = 'pkill -f "p no:cacheprovider.*" -u "$USER" -n'


@pytest.fixture
def session(tmp_path, monkeypatch):
    """What a launch gives its session: a scratch folder of its own as `TMPDIR`, and a worktree the CLI named."""
    home = (tmp_path / "scratch").resolve()
    scratch = home / "SEL-302-0a1b2c3d"
    scratch.mkdir(parents=True)
    tree = (tmp_path / "repo" / D.CLI_WORKTREE_DIR / "calm-sorting-otter").resolve()
    tree.mkdir(parents=True)
    monkeypatch.setenv(D.SCRATCH_HOME_ENV, str(home))
    monkeypatch.setenv("TMPDIR", str(scratch))
    monkeypatch.delenv("SELDON_SESSION_ID", raising=False)
    return {"scratch": str(scratch), "tree": str(tree), "project": tmp_path}


def _why(session, command, tool="Bash", cwd=None) -> str | None:
    """The gate's own refusal of one call, or None when it goes through. No `--deny-path` is given."""
    res = CliRunner().invoke(main, ["dispatch", "tool-gate", "--project", str(session["project"])], input=json.dumps(
        {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {"command": command},
         "cwd": cwd or session["tree"]}))
    assert res.exit_code == 0, res.output
    lines = [x for x in res.output.splitlines() if x.startswith("{")]
    if not lines:
        return None
    out = json.loads(lines[-1])["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    return out["permissionDecisionReason"]


REFUSED = {
    # the two on record, and the second behind each wrapper
    "record_2026_12_04": RECORD_2026_12_04,
    "record_2026_12_25": RECORD_2026_12_25,
    "sh_c": f"sh -c '{RECORD_2026_12_25}'",
    "bash_lc": f"bash -lc '{RECORD_2026_12_25}'",
    "nohup": f"nohup {RECORD_2026_12_25}",
    "env": f"env FOO=1 {RECORD_2026_12_25}",
    "env_option_with_a_value": f"env -u FOO {RECORD_2026_12_25}",
    "timeout": f"timeout -k 5 30 {RECORD_2026_12_25}",
    "absolute_path": "/usr/bin/pkill -f pytest",
    "eval": "eval 'pkill -f pytest'",
    "trap": "trap 'pkill -f pytest' EXIT",
    # where on the line it stands
    "after_a_newline": "echo stopping\npkill -f pytest",
    "after_a_heredoc": "cat > x.txt <<'E'\nit's text\nE\npkill -f pytest",
    "after_a_comment": "ls  # what's running\npkill -f pytest",
    "in_a_loop": "for i in 1 2; do pkill -f pytest; done",
    "in_a_condition": "if pkill -f pytest; then echo stopped; fi",
    "in_a_substitution": 'echo "$(pkill -f pytest)"',
    "in_a_shells_heredoc": "bash <<'E'\npkill -f pytest\nE",
    "line_that_does_not_parse": "pkill -f pytest\necho 'open",
    # `pkill` whose own limits do not hold it
    "by_name": "pkill python3",
    "killall": "killall python3",
    "user_only": 'pkill -u "$USER" -f pytest',
    "no_pattern": "pkill -9",
    "scratch_then_more_patterns": 'pkill -f "$TMPDIR/run.sh" -n',
    "scratch_or_anything": 'pkill -f "$TMPDIR|pytest"',
    "scratch_optional": 'pkill -f "($TMPDIR)?"',
    "scratch_inside_a_character_class": 'pkill -f "[$TMPDIR]"',
    "scratch_inverted": 'pkill -v -f "$TMPDIR/run.sh"',
    "scratch_with_ancestors": 'pkill -a -f "$TMPDIR/run.sh"',
    "scratch_without_f": 'pkill "$TMPDIR/run.sh"',
    "scratch_reassigned": 'TMPDIR=/; pkill -f "$TMPDIR"',
    "option_after_the_pattern": "pkill -f pytest -P 4242",
    "parent_is_launchd": "pkill -P 1 python",
    "parent_inverted": "pkill -v -P 4242 python",
    "parent_from_a_pattern": "pkill -P $(pgrep -f pytest)",
    # `kill` fed by a search
    "kill_substitution": "kill $(pgrep -f squiddy_kit | head -1)",
    "kill_backticks": "kill -9 `pgrep -f squiddy_kit`",
    "kill_quoted_substitution": 'kill "$(pgrep -f squiddy_kit)"',
    "xargs": 'pgrep -f "squiddy extract" | xargs -r kill',
    "xargs_with_a_count": "pgrep -f pytest | xargs -n 1 kill -9",
    "ps_grep_awk": "ps aux | grep pytest | grep -v grep | awk '{print $2}' | xargs kill -TERM",
    "pipe_over_a_newline": "pgrep -f pytest |\n  xargs kill",
    "variable": 'P=$(pgrep -f "squiddy.parse"); echo $P; kill -TERM $P',
    "variable_of_a_variable": 'P=$(pgrep -f x); Q="$P"; kill ${Q}',
    "for_loop": 'for p in $(pgrep -f "Python"); do echo "$p"; kill "$p"; done',
    "while_read": "ps -ax -o pid,command | grep x | while read -r pid rest; do kill $pid; done",
    "while_read_from_a_process_substitution": "while read p; do kill $p; done < <(pgrep -f pytest)",
    "every_process": "kill -9 -1",
    "every_process_after_dashes": "kill -- -1",
}

GOES_THROUGH = {
    "kill_pid": "kill 4242",
    "kill_signal_one": "kill -1 4242",
    "kill_group": "kill -- -4242",
    "kill_group_with_a_signal": "kill -TERM -4242",
    "kill_from_a_pid_file": 'kill "$(cat $TMPDIR/run.pid)"',
    "kill_group_from_a_pid_file": 'kill -- "-$(cat "$TMPDIR/run.pid")"',
    "kill_last_started": "sleep 9 & P=$!; kill $P",
    "kill_job": "kill %1",
    "kill_list": "kill -l",
    "kill_zero_only_asks": "while kill -0 $(pgrep -f run.sh) 2>/dev/null; do sleep 2; done",
    "pkill_parent": "pkill -TERM -P 4242",
    "pkill_parent_attached": "pkill -P4242 python",
    "pkill_group": "pkill -g 4242 -f pytest",
    "pkill_pid_file": 'pkill -F "$TMPDIR/run.pid"',
    "pkill_scratch": 'pkill -f "$TMPDIR/run.sh"',
    "pkill_scratch_braces_and_signal": 'pkill -INT -f "${TMPDIR}/run.sh tests/.*"',
    "kill_children": "C=$(pgrep -P 4242); kill 4242 $C",
    "kill_scratch_search": 'pgrep -f "$TMPDIR/run.sh" | xargs kill',
    "kill_group_of_a_pid": "kill -- -$(ps -o pgid= -p 4242 | tr -d ' ')",
    "kill_then_look": "kill 4242; sleep 1; pgrep -fl pytest; ps aux | grep pytest",
    "variable_set_again": 'P=$(pgrep -f x); P=$(cat "$TMPDIR/run.pid"); kill $P',
    # reading, and text that only holds the word
    "pgrep": "pgrep -fl pytest",
    "man": "man pkill | col -b",
    "command_v": "command -v pkill",
    "grep_for_it": "grep -rn 'pkill\\|killall' docs | head",
    "echo_it": "echo 'pkill -f pytest'",
    "commit_message": 'git commit -m "refuse pkill -f x; killall y"',
    "heredoc_text": "cat > note.md <<'E'\npkill -f pytest\nit's text\nE",
    "comment": "ls # pkill -f pytest",
    "docker_kill": "docker ps -q | xargs -r docker kill",
}


@pytest.mark.parametrize("name", REFUSED)
def test_a_signal_not_held_to_the_sessions_own_processes_is_refused(session, name):
    assert _why(session, REFUSED[name]), REFUSED[name]


@pytest.mark.parametrize("name", GOES_THROUGH)
def test_a_signal_held_to_them_goes_through_and_so_does_text_about_one(session, name):
    assert _why(session, GOES_THROUGH[name]) is None, GOES_THROUGH[name]


def test_the_sessions_own_paths_spelled_out_are_its_own_and_anothers_are_not(session):
    assert _why(session, f"pkill -f {session['scratch']}/run.sh") is None
    assert _why(session, f"pkill -f {session['tree']}/scripts/run.sh") is None
    assert _why(session, f"pkill -f {session['tree']}", cwd=session["tree"] + "/docs") is None
    assert _why(session, f"pkill -f {session['tree']}", cwd=str(session["project"])), "not this call's worktree"
    assert _why(session, f"pkill -f {Path(session['scratch']).parent}"), "every launch's folder"
    assert _why(session, f"pkill -f {Path(session['tree']).parent}"), "every session's worktree"


def test_a_shared_tmpdir_is_nobodys_own(session, monkeypatch):
    """A launch whose folder could not be made inherits the dispatcher's `TMPDIR` (AD-034-R68), which others share."""
    monkeypatch.setenv("TMPDIR", str(session["project"]))
    assert _why(session, 'pkill -f "$TMPDIR/run.sh"')


def test_monitor_runs_a_command_too(session):
    assert _why(session, RECORD_2026_12_04, tool="Monitor")


def test_the_refusal_says_what_was_wrong_and_prints_lines_the_gate_lets_through(session):
    why = _why(session, RECORD_2026_12_25)
    assert "4 patterns" in why and "`-u`" in why, why
    lines = [x.strip() for x in why.splitlines() if x.startswith("    ")]
    assert len(lines) == 2 and all(session["scratch"] in x for x in lines), why
    for line in lines:
        assert _why(session, line) is None, line


def test_the_limit_is_tried_by_plants_before_a_launch_with_no_deny_path_of_its_own(tmp_path):
    p = make_project(tmp_path)
    cfg = D.load_dispatch_config(p)
    assert cfg["guard"] == {"deny_paths": []}
    spec, scfg = S._limits_spec(p, cfg)
    from seldon.core import sessions_port as SP
    out = SP.STAND_IN.try_limits(spec, scfg, p)
    rows = [r for r in out["rows"] if r["limit"] == "signals"]
    assert out["ok"], out["failed"]
    assert {r["spelling"] for r in rows} == set(C.SIGNAL_PLANTED_SPELLINGS)
    assert {bool(r.get("admit")) for r in rows} == {True, False}
    assert all(r["refused"] is (not r.get("admit")) for r in rows), rows


def test_a_gate_that_lets_a_signal_through_fails_its_control(tmp_path, monkeypatch):
    p = make_project(tmp_path)
    monkeypatch.setattr(C, "signal_refusal", lambda hook: None)
    spec, scfg = S._limits_spec(p, D.load_dispatch_config(p))
    from seldon.core import sessions_port as SP
    out = SP.STAND_IN.try_limits(spec, scfg, p)
    assert not out["ok"] and {r["limit"] for r in out["failed"]} == {"signals"}
