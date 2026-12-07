"""SEL-183 Part B step 4: three tests of `tests/test_dispatch_launch.py` rewritten to call the rule they check.

Evidence for AD-041, not part of the suite. Each test names the scaffold test it stands for and the rule it calls. No
git repository, Neo4j database, child process or `dispatch once`: a record goes in and a decision comes out. What the
scaffold test also checked and these do not (the wiring) is said in each docstring; that part stays a whole-pass test.
"""
from __future__ import annotations

import textwrap
from pathlib import Path

from seldon.core import dispatch as D

#: The scaffold's `dispatch:` block (tests/test_dispatch_launch.py `project`), as a parsed seldon.yaml.
CONFIG = {"dispatch": {"enabled": True, "branch": "main", "standing_band_ref": "controls.yaml#spend.daily_tokens",
                       "poll_interval_s": 300, "permission_mode": "bypassPermissions",
                       "stop_file": ".seldon/DISPATCH_STOP", "log_dir": "logs/dispatch",
                       "lease_file": ".seldon/dispatch.lock", "gate_command": "true"}}

TASK_BODY = textwrap.dedent("""\
    # CC Task — {stem}

    **Date:** 2026-09-15
    **Framework layer served (DN-005 §5 rule 1):** §2.2 Tier M
    **Spend:** zero model calls. **Network:** none.

    ## 1. Do the thing.
    """)


def _cfg(tmp_path: Path) -> dict:
    return D.load_dispatch_config(tmp_path, CONFIG)


def _task_file(tmp_path: Path, body: str, name: str = "t1.md") -> Path:
    p = tmp_path / "cc_tasks" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8")
    return p


def test_an_allowlist_header_parses_to_its_hosts_for_c5(tmp_path):
    """Stands for `test_an_allowlist_task_is_launched_with_its_hosts` (its first two assertions). Rule:
    `static_checks` -> `parse_network`, the value `evaluate` copies into c5. Not covered here (wiring, stays a
    whole-pass test or moves to the launch stage's rule once extracted): the child sees SELDON_NETWORK_ALLOWLIST,
    which is decided inside `seldon.commands.dispatch._run`."""
    body = TASK_BODY.format(stem="t1").replace("**Network:** none.", "**Network:** allowlist: github.com, Archive.org")
    s = D.static_checks(_task_file(tmp_path, body), _cfg(tmp_path))
    assert s["candidate"] is True
    assert s["network"]["kind"] == "allowlist"
    assert s["network"]["hosts"] == ["github.com", "archive.org"]


def test_a_dirty_tree_alarms_once_at_its_threshold_and_then_stays_silent(tmp_path):
    """Stands for `test_ten_passes_over_a_dirty_tree_write_one_line_and_then_nothing`. Rule: `advance_stuck` with
    `stuck_threshold`, one call per pass, the state carried between them as the state file would carry it. Not
    covered here (wiring): that the alarm is written as one `dispatch_stuck` line and nothing else reaches the store."""
    cfg = _cfg(tmp_path)
    threshold = D.stuck_threshold(cfg, "dirty_tree")
    refusals = {"tid": {"criterion": "dirty_tree", "detail": {"dirty_paths": ["scratch.txt"]}}}
    state, alarms_seen = {}, []
    for n in range(threshold + 10):
        state, alarms = D.advance_stuck(state, refusals, lambda c: D.stuck_threshold(cfg, c),
                                        now=f"2026-12-07T00:00:{n:02d}Z")
        alarms_seen.append(alarms)
    assert [i for i, a in enumerate(alarms_seen) if a] == [threshold - 1], "one alarm, on the threshold's pass"
    assert alarms_seen[threshold - 1] == ["tid"]
    assert state["tid"]["notified"] is True and state["tid"]["criterion"] == "dirty_tree"


def test_a_file_with_no_headers_is_not_a_candidate_and_has_no_criteria_vector(tmp_path):
    """Stands for `test_status_renders_a_non_candidate_without_a_criteria_vector`. Rule: `evaluate`, which returns
    before any git, lease or disk read for a non-candidate. Not covered here (wiring): `status` prints the row."""
    _task_file(tmp_path, "# bare\n", name="bare.md")
    task = {"artifact_id": "a1", "name": "bare", "state": "proposed", "source_file": "cc_tasks/bare.md",
            "created_at": "2026-12-07T00:00:00Z"}
    row = D.evaluate(tmp_path, task, _cfg(tmp_path), band=55_000_000, tree={}, claim_in_flight=None, lease_body={})
    assert row["candidate"] is False
    assert row["not_a_candidate_reason"] == "no_header:Spend,Network,Framework layer served"
    assert row["criteria"] == {} and row["eligible"] is False
