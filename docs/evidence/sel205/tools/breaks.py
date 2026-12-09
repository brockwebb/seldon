"""SEL-205 hand-made breaks (SEL-193's, SEL-195's and SEL-196's harness, re-pointed).

`python breaks.py <tar> <break_id> <label> <pytest args>`

Extracts <tar> into /tmp/sel205/brk/<label>, applies one break (an exact, once-only text replacement, or a SEL-169
seed `SEED:<id>:<path>:<fn>` inserted by ast), links the primary checkout's .env, and runs run.sh there detached
(junit + log under /tmp/sel205/out/<label>.*). The caller polls the log for its EXIT line. `NONE` applies no break.

A break is looked up in BRANCH_BREAKS when the tree carries `seldon/core/finish_rule.py` (the branch) and the id is
there, else in BREAKS: a claim that moved into the rule module is broken where the branch keeps it.
"""
import ast
import os
import subprocess
import sys
import tarfile
from pathlib import Path

DW = "seldon/commands/dispatch_worktree.py"
CD = "seldon/core/dispatch.py"
CMD = "seldon/commands/dispatch.py"
FR = "seldon/core/finish_rule.py"
RUN = Path(__file__).with_name("run.sh")

_COMMITTED = "    committed = WT.show(project_dir, branch, result_rel) is not None\n"
_BLOCKED_TOO = [
    (CD, 'DISPATCHABLE_STATES = ("proposed", "accepted")\n', 'DISPATCHABLE_STATES = ("proposed", "accepted", "blocked")\n'),
    (CMD, 'CLAIM_PATH = {"proposed": ["accepted", "in_progress"], "accepted": ["in_progress"]}\n',
     'CLAIM_PATH = {"proposed": ["accepted", "in_progress"], "accepted": ["in_progress"], '
     '"blocked": ["in_progress"]}\n'),
]

BREAKS = {
    # ---- wiring breaks: how the finish reads its facts and acts on the decision (the same text on base and branch)
    # WB1: the RESULT is read from the worktree's disk, not from the branch
    "WB1_committed_from_disk": (DW, _COMMITTED,
        '    committed = (project_dir / extra["worktree"] / result_rel).is_file()\n'),
    # WB2: the RESULT is taken as committed whatever the branch holds
    "WB2_committed_always": (DW, _COMMITTED, "    committed = True\n"),
    # WB3: a failed session is merged instead of blocked (base: the cascade's branch; branch: the shell's dispatch)
    "WB3_failed_merges": (DW,
        '        if code != 0 or not committed or graph_state not in ("in_progress", "completed"):\n'
        '            with lease_cm():\n',
        "        if False:\n            with lease_cm():\n"),
    # WB4: the finish records exit 0 whatever the session exited with
    "WB4_exit_recorded_0": (DW,
        '              "exit_code": code, "wall_clock_s": wall, "result_present": committed,\n',
        '              "exit_code": 0, "wall_clock_s": wall, "result_present": committed,\n'),
    # WB5: a blocked task is a candidate again, so the next pass relaunches it
    "WB5_blocked_relaunched": _BLOCKED_TOO,
    # WB6 (added on resume): the finish record carries no log path (the session that reached the model)
    "WB6_log_path_dropped": (DW,
        '              "log_path": D.config_rel(project_dir, log_path), "mode": "worktree",\n'
        '              "worktree": extra["worktree"],',
        '              "log_path": None, "mode": "worktree",\n'
        '              "worktree": extra["worktree"],'),
    # WB7 (added on resume): the finish record does not carry the graph state the finish observed
    "WB7_graph_state_dropped": (DW, '"result_path": result_rel, "graph_state_observed": graph_state,\n',
                                '"result_path": result_rel, "graph_state_observed": None,\n'),
    # ---- rule breaks on the base, where each rule is still inline in finish_session
    # RB1: a non-zero exit with the RESULT committed is not a failed session
    "RB1_exit_ignored": (DW,
        '        if code != 0 or not committed or graph_state not in ("in_progress", "completed"):\n',
        '        if not committed or graph_state not in ("in_progress", "completed"):\n'),
    # RB2: a task that ended under its session (terminal) goes on down the cascade
    "RB2_terminal_through": (DW, "        if graph_state in S.QS.TERMINAL_TASK_STATES:\n", "        if False:\n"),
    # RB3: the dispatcher's hard stop is not read
    "RB3_hard_stop_ignored": (DW, "        if stops:\n", "        if False:\n"),
    # RB4: the third interruption is redriven as `interrupted`
    "RB4_thrice_as_interrupted": (DW,
        'outcome = (INT.INTERRUPTED if reading["resumes_before"] < INT.MAX_RESUMES\n',
        "outcome = (INT.INTERRUPTED if True\n"),
    # RB5: a branch written by an unverified model merges
    "RB5_substituted_merges": (DW, '        if not receipt["ok"]:\n', "        if False:\n"),
    # RB6: a breaker trip blocks even green work
    "RB6_breaker_vetoes_green": (DW, '        if classifier["breaker"] and not breaker_green:\n',
                                 '        if classifier["breaker"]:\n'),
}
# The same claims on the branch, broken where the branch keeps them (the rule module and its call site).
BRANCH_BREAKS = {
    "WB3_failed_merges": (DW,
        "        if decision[\"outcome\"] == FR.MERGE:\n",
        "        if decision[\"outcome\"] in (FR.MERGE, FR.SESSION_FAILED):\n"),
    "RB1_exit_ignored": (FR,
        '    if facts["exit_code"] != 0 or not facts["committed"] or facts["graph_state"] not in RUNNING_OR_DONE:\n',
        '    if not facts["committed"] or facts["graph_state"] not in RUNNING_OR_DONE:\n'),
    "RB2_terminal_through": (FR, '    if facts["graph_state"] in facts["terminal_states"]:\n', "    if False:\n"),
    "RB3_hard_stop_ignored": (FR, "    if stops:\n", "    if False:\n"),
    "RB4_thrice_as_interrupted": (FR,
        '            outcome = INTERRUPTED if reading["resumes_before"] < facts["max_resumes"] else INTERRUPTED_THRICE\n',
        "            outcome = INTERRUPTED\n"),
    "RB5_substituted_merges": (FR, '    if not facts["receipt_ok"]:\n', "    if False:\n"),
    "RB6_breaker_vetoes_green": (FR,
        '    if facts["breaker"] and not facts["green"]:\n',
        '    if facts["breaker"]:\n'),
}


def main(argv):
    tar, bid, label, *pytest_args = argv
    root = Path("/tmp/sel205/brk") / label
    root.mkdir(parents=True, exist_ok=False)
    with tarfile.open(tar) as t:
        t.extractall(root)
    os.symlink(Path(os.environ["SELDON_PRIMARY_CHECKOUT"]) / ".env", root / ".env")
    branch = (root / FR).exists()
    if bid.startswith("SEED:"):
        # SEL-169's seed shape: a raise as the first statement of the function's body (always on here).
        _, sid, rel, fn = bid.split(":")
        path = root / rel
        lines = path.read_text().splitlines(keepends=True)
        node = next(n for n in ast.walk(ast.parse("".join(lines)))
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == fn)
        first = node.body[0]
        lines.insert(first.lineno - 1, f'{" " * first.col_offset}raise RuntimeError("SEL169_SEED_{sid}")\n')
        path.write_text("".join(lines))
    elif bid != "NONE":
        spec = BRANCH_BREAKS.get(bid) if branch and bid in BRANCH_BREAKS else BREAKS.get(bid)
        if spec is None:
            raise SystemExit(f"unknown break {bid}")
        for rel, old, new in (spec if isinstance(spec, list) else [spec]):
            path = root / rel
            text = path.read_text()
            if text.count(old) != 1:
                raise SystemExit(f"{bid}: expected the text once in {rel}, found {text.count(old)}")
            path.write_text(text.replace(old, new))
    p = subprocess.Popen(["bash", str(RUN), label, *pytest_args], cwd=root, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(p.pid, root)


if __name__ == "__main__":
    main(sys.argv[1:])
